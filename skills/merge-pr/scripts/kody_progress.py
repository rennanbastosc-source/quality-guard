#!/usr/bin/env python3
"""Acompanha uma revisão do Kody em andamento e narra o progresso.

Uso (em segundo plano, pelo Monitor, logo depois do `@kody start-review`):
    python3 <plugin quality-guard>/skills/merge-pr/scripts/kody_progress.py <N> [--since ISO] [--repo owner/repo]
        [--interval 20] [--timeout 3600] [--heartbeat 300]

- Consulta `kodus pr reviews <N> --repo-id <id> --json` a cada --interval segundos. Usa
  --repo-id porque o filtro por nome da CLI (0.4.22) devolve vazio.
- Acompanha a execução mais recente iniciada a partir de --since (padrão: agora menos 2 min).
  O `reviewedCommitSha` só é preenchido no fim, por isso a execução é escolhida pelo horário.
- Imprime uma linha a cada mudança de estágio e um "ainda em ..." a cada --heartbeat segundos.
- Grava o estado em ~/.cache/kody-monitor/<owner>-<repo>-<N>.json para a statusline
  (~/.claude/statusline/compose.cjs) desenhar a ampulheta.

Saída: 0 revisão concluída (success); 2 pulada (skipped); 1 erro do Kody; 3 timeout;
4 CLI indisponível (sem kodus, sem login ou sem acesso): siga a 2.4 sem o monitor.
"""
from __future__ import annotations

import argparse
import atexit
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

STATE_DIR = Path(os.environ.get("KODY_MONITOR_DIR", Path.home() / ".cache" / "kody-monitor"))
TERMINAL_OK = {"success"}
TERMINAL_SKIP = {"skipped"}
RUNNING = {"in_progress", "pending", "queued"}
FAILURES_BEFORE_GIVING_UP = 3


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def fmt_elapsed(seconds: float) -> str:
    seconds = max(0, int(seconds))
    minutes, sec = divmod(seconds, 60)
    return f"{minutes}m{sec:02d}s" if minutes else f"{sec}s"


def run(cmd: list[str], timeout: int = 60) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=True, timeout=timeout).stdout


def resolve_repo(explicit: str | None) -> tuple[str, str]:
    """Devolve (owner/repo, id numérico do GitHub, que é o repositoryId do Kodus)."""
    name = explicit or run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"]).strip()
    repo_id = run(["gh", "api", f"repos/{name}", "--jq", ".id"]).strip()
    return name, repo_id


def fetch_runs(pr: int, repo_id: str) -> list[dict]:
    out = run(["kodus", "pr", "reviews", str(pr), "--repo-id", repo_id, "--json", "--limit", "5"])
    return json.loads(out).get("runs", [])


def pick_run(runs: list[dict], since: datetime) -> dict | None:
    candidates = []
    for r in runs:
        started = parse_iso((r.get("automationExecution") or {}).get("createdAt"))
        if started and started >= since:
            candidates.append((started, r))
    return max(candidates, key=lambda c: c[0])[1] if candidates else None


# Estágios internos que o Kody manda sem rótulo (stageLabel == stageName em PascalCase).
STAGE_NAMES = {
    "ResolveConfigStage": "Resolving Configuration",
    "ValidateSuggestionsStage": "Validating Suggestions",
    "AggregateResultsStage": "Aggregating Results",
}


def stage_label(stage: dict) -> str:
    """Rótulo legível: o do Kody, o do mapa ou o PascalCase separado em palavras."""
    name = stage.get("stageName") or ""
    label = stage.get("stageLabel") or name
    return humanize(label)


def humanize(label: str) -> str:
    if label in STAGE_NAMES:
        return STAGE_NAMES[label]
    if re.fullmatch(r"(?:[A-Z][a-z0-9]+)+", label):
        words = re.findall(r"[A-Z][a-z0-9]+", label)
        if len(words) > 1 and words[-1] == "Stage":
            words = words[:-1]
        return " ".join([words[0]] + [w.lower() for w in words[1:]])
    return label


def describe(run_: dict) -> dict:
    """Resume uma execução: status, estágios em andamento e números do fim."""
    execution = run_.get("automationExecution") or {}
    timeline = run_.get("codeReviewTimeline") or []
    active = [s for s in timeline if s.get("status") in RUNNING]
    # Estágios em paralelo: o mais recente costuma ser o mais informativo
    # ("Generalist Agent — investigating..."), os demais vão junto.
    active.sort(key=lambda s: s.get("createdAt") or "")
    labels = [stage_label(s) or "?" for s in active]
    stage_started = active[-1].get("createdAt") if active else None
    last = timeline[-1] if timeline else {}
    comments = None
    for s in timeline:
        m = re.search(r"\((\d+) comments?\)", s.get("stageLabel") or "")
        if m:
            comments = int(m.group(1))
    counts = run_.get("suggestionsCount") or {}
    return {
        "status": execution.get("status") or "unknown",
        "startedAt": execution.get("createdAt"),
        "updatedAt": execution.get("updatedAt"),
        "stages": labels,
        "stage": labels[-1] if labels else stage_label(last),
        "stageStartedAt": stage_started,
        "message": (last.get("message") or execution.get("errorMessage") or "").strip(),
        "reviewedSha": run_.get("reviewedCommitSha"),
        "comments": comments,
        "unresolvedBySeverity": counts.get("unresolvedBySeverity"),
    }


class State:
    def __init__(self, repo: str, pr: int, requested_at: datetime):
        owner, name = repo.split("/", 1)
        self.path = STATE_DIR / f"{owner}-{name}-{pr}.json"
        self.data = {
            "repo": repo,
            "pr": pr,
            "pid": os.getpid(),
            "requestedAt": iso(requested_at),
            "status": "waiting",
            "stage": "aguardando o Kody começar",
        }
        self.final = False

    def write(self, **fields) -> None:
        self.data.update(fields, heartbeat=iso(now_utc()))
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False))
        tmp.replace(self.path)

    def drop_if_unfinished(self) -> None:
        # Interrompido no meio: a statusline não pode ficar com uma ampulheta órfã.
        if not self.final:
            self.path.unlink(missing_ok=True)


def severity_text(sev: dict | None) -> str:
    if not sev:
        return ""
    parts = [f"{v} {k}" for k, v in sev.items() if v]
    return f" · não resolvidos: {', '.join(parts)}" if parts else " · nenhum não resolvido"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")   # Windows: pipe em cp1252 não imprime ✅ ⛔ ❌
    ap = argparse.ArgumentParser()
    ap.add_argument("pr", type=int)
    ap.add_argument("--repo")
    ap.add_argument("--since", help="ISO 8601; padrão: agora menos 2 min")
    ap.add_argument("--interval", type=int, default=20)
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--heartbeat", type=int, default=300)
    args = ap.parse_args()

    since = parse_iso(args.since) if args.since else now_utc() - timedelta(minutes=2)
    if since is None:
        print(f"KODY_MONITOR_UNAVAILABLE --since inválido: {args.since}", flush=True)
        return 4
    try:
        repo, repo_id = resolve_repo(args.repo)
        fetch_runs(args.pr, repo_id)
    except (subprocess.SubprocessError, OSError, json.JSONDecodeError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        print(f"KODY_MONITOR_UNAVAILABLE {detail.strip()[:300]}", flush=True)
        return 4

    state = State(repo, args.pr, since)
    atexit.register(state.drop_if_unfinished)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    state.write()
    print(f"[Kody #{args.pr}] monitor ligado · {repo} · aguardando o Kody começar", flush=True)

    deadline = time.monotonic() + args.timeout
    last_key = None
    last_print = time.monotonic()
    failures = 0
    while time.monotonic() < deadline:
        try:
            current = pick_run(fetch_runs(args.pr, repo_id), since)
            failures = 0
        except (subprocess.SubprocessError, OSError, json.JSONDecodeError) as exc:
            failures += 1
            if failures >= FAILURES_BEFORE_GIVING_UP:
                print(f"KODY_MONITOR_UNAVAILABLE {failures} consultas seguidas falharam: {exc}", flush=True)
                return 4
            time.sleep(args.interval)
            continue

        if current is None:
            state.write()
            time.sleep(args.interval)
            continue

        info = describe(current)
        state.write(**info)
        started = parse_iso(info["startedAt"]) or since
        status = info["status"]
        # Terminada: a duração vai até o último update da execução, não até esta consulta.
        end = (parse_iso(info["updatedAt"]) if status not in RUNNING else None) or now_utc()
        elapsed = fmt_elapsed((end - started).total_seconds())

        if status not in RUNNING:
            state.final = True
            state.write(finishedAt=iso(now_utc()))
            sha = (info["reviewedSha"] or "")[:7]
            if status in TERMINAL_OK:
                n = info["comments"]
                found = f"{n} comentário(s) novo(s)" if n is not None else "sem comentário novo"
                print(f"[Kody #{args.pr}] ✅ concluído em {elapsed} · commit {sha} · {found}"
                      f"{severity_text(info['unresolvedBySeverity'])}", flush=True)
                return 0
            kind = "⛔ pulado" if status in TERMINAL_SKIP else f"❌ {status}"
            print(f"[Kody #{args.pr}] {kind} em {elapsed} · {info['message'] or 'sem mensagem'}", flush=True)
            return 2 if status in TERMINAL_SKIP else 1

        key = (status, tuple(info["stages"]))
        if key != last_key or time.monotonic() - last_print >= args.heartbeat:
            prefix = "" if key != last_key else "ainda em "
            stages = " ∥ ".join(info["stages"]) or info["stage"]
            print(f"[Kody #{args.pr}] {prefix}{stages} · {elapsed}", flush=True)
            last_key, last_print = key, time.monotonic()
        time.sleep(args.interval)

    print(f"[Kody #{args.pr}] ⏱ timeout de {args.timeout}s sem fim da revisão", flush=True)
    return 3


if __name__ == "__main__":
    sys.exit(main())
