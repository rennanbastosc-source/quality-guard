#!/usr/bin/env python3
"""Acompanha uma revisão do Kody em andamento e mostra o progresso na statusline.

Uso (em segundo plano, após o push que dispara a revisão automática ou após um pedido manual):
    python3 <plugin quality-guard>/skills/merge-pr/scripts/kody_progress.py <N> [--since ISO] [--repo owner/repo]
        [--interval 20] [--timeout 3600] [--narrate] [--heartbeat 300]

- Consulta `kodus pr reviews <N> --repo-id <id> --json` a cada --interval segundos. Usa
  --repo-id porque o filtro por nome da CLI (0.4.22) devolve vazio.
- Acompanha a execução mais recente iniciada a partir de --since (padrão: agora menos 2 min).
  O `reviewedCommitSha` só é preenchido no fim, por isso a execução é escolhida pelo horário.
- Na largada mede o diff que o Kody vai revisar (a PR inteira na primeira revisão; do último
  commit revisado até o head nas incrementais) e escolhe a estimativa de tempo pela faixa de
  tamanho (quadro em SEED, recalculado com o histórico local quando a faixa tem dados).
- Grava o estado em ~/.cache/kody-monitor/<owner>-<repo>-<N>.json; a statusline
  (~/.claude/statusline/compose.cjs) desenha duas linhas: tempo e ritmo contra a estimativa,
  e a trilha das etapas (preparo, análise, publicação).
- **Silencioso durante a revisão:** a stdout recebe uma linha só, a do fim (ou o erro), para
  não interromper o agente. --narrate imprime também as frases e um aviso a cada --heartbeat
  segundos, para clientes sem statusline.

Saída: 0 revisão concluída (success); 2 pulada (skipped); 1 erro do Kody; 3 timeout;
4 CLI indisponível (sem kodus, sem login ou sem acesso): siga a 2.4 sem o monitor.
"""
from __future__ import annotations

import argparse
import atexit
import json
import os
import random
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
QUERY_ERRORS = (subprocess.SubprocessError, OSError, json.JSONDecodeError)
BACKOFF_CAP = 300   # segundos: teto da espera entre tentativas depois de falha
# Erro da CLI que não passa com nova tentativa: credencial recusada ou acesso negado. `404`,
# `not found` e `login` ficam de fora: aparecem também em falha passageira (o Kody ainda sem a
# execução recém-pedida, DNS), e sair na primeira delas tiraria a statusline da revisão inteira.
PERMANENT_ERROR = re.compile(r"\b(401|403)\b|unauthori[sz]ed|forbidden|not logged in", re.IGNORECASE)

# Quadro de tempo por tamanho do diff revisado (linhas somadas e removidas), em segundos:
# mediana e p80 de 74 revisões concluídas em 4 repos (2026-12-08 a 2026-12-10). Quase todo o
# tempo é do Agent-Based Code Review; as demais etapas somam menos de 30 s.
SEED = [
    # (até N linhas, mediana, p80, revisões)
    (50, 511, 658, 23),
    (200, 720, 1035, 27),
    (1000, 718, 1146, 11),
    (None, 1190, 1309, 13),
]
SEED_ALL = (688, 1149, 74)
HISTORY_MIN = 8   # abaixo disso, a faixa do histórico local não substitui o quadro semente

PHASE_ANALYSIS, PHASE_BUSINESS, PHASE_PUBLISH, PHASE_PREP = "analysis", "business", "publishing", "prep"
PUBLISH_STAGES = {
    "CreateFileCommentsStage", "CreatePrLevelCommentsStage", "ValidateSuggestionsStage",
    "AggregateResultsStage", "UpdateCommentsAndGenerateSummaryStage", "DecidePrApprovalStage",
    "RequestChangesOrApproveStage",
}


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


def fmt_minutes(seconds: float) -> str:
    return f"{max(1, round(seconds / 60))} min"


def run(cmd: list[str], timeout: int = 60) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=True, timeout=timeout).stdout


def resolve_repo(explicit: str | None) -> tuple[str, str]:
    """Devolve (owner/repo, id numérico do GitHub, que é o repositoryId do Kodus)."""
    name = explicit or run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"]).strip()
    repo_id = run(["gh", "api", f"repos/{name}", "--jq", ".id"]).strip()
    return name, repo_id


def fetch_runs(pr: int, repo_id: str) -> list[dict]:
    out = run(["kodus", "pr", "reviews", str(pr), "--repo-id", repo_id, "--json", "--limit", "10"])
    return json.loads(out).get("runs", [])


def permanent_error(exc: BaseException) -> bool:
    """Falha que nova tentativa não resolve: a CLI sumiu ou recusou a credencial/o acesso."""
    if isinstance(exc, FileNotFoundError):
        return True
    if isinstance(exc, subprocess.CalledProcessError):
        return bool(PERMANENT_ERROR.search(exc.stderr or ""))
    return False


def backoff(interval: int, failures: int) -> float:
    """Espera exponencial com jitter entre tentativas que falharam (1ª falha ≈ interval)."""
    return min(BACKOFF_CAP, interval * 2 ** (failures - 1) * random.uniform(0.5, 1.5))


def started_at(run_: dict) -> datetime | None:
    return parse_iso((run_.get("automationExecution") or {}).get("createdAt"))


def pick_run(runs: list[dict], since: datetime) -> dict | None:
    candidates = [(t, r) for r in runs if (t := started_at(r)) and t >= since]
    return max(candidates, key=lambda c: c[0])[1] if candidates else None


def previous_reviewed(runs: list[dict], since: datetime) -> str | None:
    """Último commit que o Kody revisou antes deste pedido: a base da revisão incremental."""
    done = [(t, r["reviewedCommitSha"]) for r in runs
            if r.get("reviewedCommitSha") and (t := started_at(r)) and t < since]
    return max(done)[1] if done else None


def review_size(repo: str, pr: int, runs: list[dict], since: datetime) -> dict | None:
    """Arquivos e linhas que esta revisão vai cobrir. None quando o GitHub não responde."""
    try:
        facts = json.loads(run(["gh", "pr", "view", str(pr), "--repo", repo, "--json",
                                "headRefOid,additions,deletions,changedFiles"]))
        head = facts["headRefOid"]
        prev = previous_reviewed(runs, since)
        if prev and prev != head:
            out = run(["gh", "api", f"repos/{repo}/compare/{prev}...{head}", "--jq",
                       "[(.files | length), (.files | map(.additions + .deletions) | add // 0)]"])
            files, lines = json.loads(out)
            return {"files": int(files), "lines": int(lines), "kind": "incremental"}
        return {"files": int(facts["changedFiles"]), "lines": int(facts["additions"]) + int(facts["deletions"]),
                "kind": "inicial"}
    except (*QUERY_ERRORS, KeyError, TypeError, ValueError):
        return None


def bucket_of(lines: int) -> int:
    return next(i for i, (top, *_rest) in enumerate(SEED) if top is None or lines <= top)


def quantile(values: list[float], p: float) -> float:
    xs = sorted(values)
    k = (len(xs) - 1) * p
    low = int(k)
    high = min(low + 1, len(xs) - 1)
    return xs[low] + (xs[high] - xs[low]) * (k - low)


def history_path() -> Path:
    return STATE_DIR / "history.jsonl"


def load_history() -> list[dict]:
    try:
        rows = [json.loads(line) for line in history_path().read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, json.JSONDecodeError):
        return []
    # Linha JSON válida que não é objeto (`null`, `[]`) é descartada, não derruba o monitor.
    return [r for r in rows if isinstance(r, dict)
            and isinstance(r.get("lines"), int) and isinstance(r.get("secs"), (int, float))]


def record_history(lines: int, secs: float) -> None:
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with history_path().open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"lines": lines, "secs": round(secs, 1), "at": iso(now_utc())}) + "\n")
    except OSError:
        pass   # histórico é melhoria da estimativa; falhar nele não muda o resultado da revisão


def estimate(size: dict | None, history: list[dict]) -> dict:
    """Mediana e p80 esperados para o tamanho. Sem tamanho, o quadro geral."""
    if size is None:
        median, p80, n = SEED_ALL
        return {"median": median, "p80": p80, "n": n, "source": "geral"}
    i = bucket_of(size["lines"])
    local = [r["secs"] for r in history if bucket_of(r["lines"]) == i]
    if len(local) >= HISTORY_MIN:
        return {"median": round(quantile(local, 0.5)), "p80": round(quantile(local, 0.8)), "n": len(local),
                "source": "histórico"}
    _top, median, p80, n = SEED[i]
    return {"median": median, "p80": p80, "n": n, "source": "quadro"}


def pace(elapsed: float, est: dict) -> str:
    """Onde a revisão está contra o esperado para o tamanho dela."""
    median, p80 = est["median"], est["p80"]
    if elapsed < median:
        return f"faltam ~{fmt_minutes(median - elapsed)} · costuma levar {fmt_minutes(median)}, até {fmt_minutes(p80)}"
    if elapsed < p80:
        return f"passou do típico ({fmt_minutes(median)}), ainda normal até {fmt_minutes(p80)}"
    return f"acima do normal para esse tamanho (costuma acabar até {fmt_minutes(p80)})"


def size_text(size: dict) -> str:
    files = "1 arquivo" if size["files"] == 1 else f"{size['files']} arquivos"
    return f"{files}, {size['lines']} linhas"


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


def phase_of(stage_names: list[str]) -> str | None:
    """Fase da revisão pelos estágios ativos; a análise do agente manda quando corre em paralelo."""
    if not stage_names:
        return None
    if any(n == "AgentReviewStage" or n.startswith("AgentReview::") for n in stage_names):
        return PHASE_ANALYSIS
    if "BusinessLogicValidationStage" in stage_names:
        return PHASE_BUSINESS
    if any(n in PUBLISH_STAGES for n in stage_names):
        return PHASE_PUBLISH
    return PHASE_PREP


def describe(run_: dict) -> dict:
    """Resume uma execução: status, estágios em andamento, fase e números do fim."""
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
        "phase": phase_of([s.get("stageName") or "" for s in active]),
        "message": (last.get("message") or execution.get("errorMessage") or "").strip(),
        "reviewedSha": run_.get("reviewedCommitSha"),
        "comments": comments,
        "unresolvedBySeverity": counts.get("unresolvedBySeverity"),
    }


class Narrator:
    """Transforma as fases em frases e guarda quanto durou cada uma."""

    def __init__(self, size: dict | None):
        self.size = size
        self.phase: str | None = None
        self.phase_since: datetime | None = None
        self.prep_took: float | None = None
        self.analysis_took: float | None = None

    def advance(self, phase: str | None, started: datetime, now: datetime) -> None:
        if phase is None or phase == self.phase:
            return   # entre dois estágios não há nenhum ativo: segue na fase anterior
        if phase == PHASE_ANALYSIS and self.phase == PHASE_PREP:
            # Só quando viu o preparo: monitor ligado com a análise já em curso não sabe quanto levou.
            self.prep_took = (now - started).total_seconds()
        if self.phase == PHASE_ANALYSIS and self.phase_since:
            self.analysis_took = (now - self.phase_since).total_seconds()
        self.phase, self.phase_since = phase, now

    def note(self) -> str:
        if self.phase is None:
            return "Esperando o Kody iniciar a revisão."
        if self.phase == PHASE_PREP:
            what = f" {size_text(self.size)} ({self.size['kind']})." if self.size else ""
            return f"Começou a revisão.{what} Preparando o contexto."
        if self.phase == PHASE_ANALYSIS:
            took = f"Preparação levou {fmt_elapsed(self.prep_took)}. " if self.prep_took is not None else ""
            return f"{took}O agente está lendo o código; é a parte longa."
        if self.phase == PHASE_BUSINESS:
            return "Conferindo as regras de negócio do repo."
        took = f"Análise levou {fmt_elapsed(self.analysis_took)}. " if self.analysis_took is not None else ""
        return f"{took}Publicando os comentários."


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


def summary_text(info: dict, took: float) -> str:
    """Frase do fim para a statusline: tempo real, comentários e o que ficou pendente."""
    status = info["status"]
    if status in TERMINAL_SKIP:
        return f"O Kody pulou a revisão: {info['message'] or 'sem motivo informado'}."
    if status not in TERMINAL_OK:
        return f"A revisão falhou ({status}): {info['message'] or 'sem mensagem'}."
    n = info["comments"]
    found = "nenhum comentário novo" if not n else ("1 comentário novo" if n == 1 else f"{n} comentários novos")
    sev = info["unresolvedBySeverity"] or {}
    open_ = [f"{v} {k}" for k, v in sev.items() if v]
    pending = f", pendentes: {', '.join(open_)}" if open_ else (", nada pendente" if sev else "")
    return f"Pronto em {fmt_elapsed(took)}: {found}{pending}."


def final_line(pr: int, info: dict, took: float) -> tuple[str, int]:
    """A única linha que vai para o agente: o resultado e o código de saída."""
    status = info["status"]
    elapsed = fmt_elapsed(took)
    if status in TERMINAL_OK:
        sha = (info["reviewedSha"] or "")[:7]
        n = info["comments"]
        found = f"{n} comentário(s) novo(s)" if n is not None else "sem comentário novo"
        return (f"[Kody #{pr}] ✅ concluído em {elapsed} · commit {sha} · {found}"
                f"{severity_text(info['unresolvedBySeverity'])}"), 0
    kind = "⛔ pulado" if status in TERMINAL_SKIP else f"❌ {status}"
    return f"[Kody #{pr}] {kind} em {elapsed} · {info['message'] or 'sem mensagem'}", (2 if status in TERMINAL_SKIP else 1)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("pr", type=int)
    ap.add_argument("--repo")
    ap.add_argument("--since", help="ISO 8601; padrão: agora menos 2 min")
    ap.add_argument("--interval", type=int, default=20)
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--narrate", action="store_true", help="imprime também o progresso (clientes sem statusline)")
    ap.add_argument("--heartbeat", type=int, default=300, help="com --narrate: aviso de ritmo a cada N segundos")
    return ap.parse_args()


class Monitor:
    def __init__(self, args: argparse.Namespace, repo: str, repo_id: str, since: datetime, runs: list[dict]):
        self.args, self.repo_id, self.since = args, repo_id, since
        self.size = review_size(repo, args.pr, runs, since)
        self.est = estimate(self.size, load_history())
        self.narrator = Narrator(self.size)
        self.state = State(repo, args.pr, since)
        self.last_note: str | None = None
        self.last_print = time.monotonic()

    def say(self, text: str) -> None:
        if self.args.narrate:
            print(f"[Kody #{self.args.pr}] {text}", flush=True)
            self.last_print = time.monotonic()

    def publish(self, info: dict | None) -> None:
        """Grava o estado da statusline e, com --narrate, imprime o que mudou."""
        now = now_utc()
        started = (parse_iso(info["startedAt"]) if info else None) or self.since
        if info:
            self.narrator.advance(info["phase"], started, now)
        note = self.narrator.note()
        elapsed = (now - started).total_seconds()
        ritmo = pace(elapsed, self.est) if info else ""
        # Entre dois estágios o Kody não tem nenhum ativo: a statusline segue na última fase vista.
        self.state.write(**{**(info or {}), "phase": self.narrator.phase}, note=note, pace=ritmo,
                         size=self.size, estimate=self.est)
        if note != self.last_note:
            self.say(f"{note} {ritmo[0].upper()}{ritmo[1:]}." if ritmo else note)
            self.last_note = note
        elif time.monotonic() - self.last_print >= self.args.heartbeat:
            # Antes da primeira execução não há ritmo: o aviso diz há quanto tempo espera.
            self.say(f"{fmt_elapsed(elapsed)} · {ritmo}." if ritmo else f"{fmt_elapsed(elapsed)} · {note}")

    def finish(self, info: dict) -> int:
        started = parse_iso(info["startedAt"]) or self.since
        # A duração vai até o último update da execução, não até esta consulta.
        took = ((parse_iso(info["updatedAt"]) or now_utc()) - started).total_seconds()
        self.state.final = True
        self.state.write(**info, finishedAt=iso(now_utc()), summary=summary_text(info, took))
        if info["status"] in TERMINAL_OK and self.size:
            record_history(self.size["lines"], took)
        line, code = final_line(self.args.pr, info, took)
        print(line, flush=True)
        return code

    def loop(self) -> int:
        atexit.register(self.state.drop_if_unfinished)
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
        self.publish(None)
        deadline = time.monotonic() + self.args.timeout
        failures = 0
        while time.monotonic() < deadline:
            try:
                current = pick_run(fetch_runs(self.args.pr, self.repo_id), self.since)
                failures = 0
            except QUERY_ERRORS as exc:
                failures += 1
                if permanent_error(exc):
                    detail = " ".join((getattr(exc, "stderr", "") or str(exc)).split())[:300]   # uma linha só
                    print(f"KODY_MONITOR_UNAVAILABLE erro permanente: {detail}", flush=True)
                    return 4
                if failures >= FAILURES_BEFORE_GIVING_UP:
                    print(f"KODY_MONITOR_UNAVAILABLE {failures} consultas seguidas falharam: {exc}", flush=True)
                    return 4
                time.sleep(backoff(self.args.interval, failures))
                continue
            info = describe(current) if current else None
            if info and info["status"] not in RUNNING:
                return self.finish(info)
            self.publish(info)
            time.sleep(self.args.interval)
        print(f"[Kody #{self.args.pr}] ⏱ timeout de {self.args.timeout}s sem fim da revisão", flush=True)
        return 3


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")   # Windows: pipe em cp1252 não imprime ✅ ⛔ ❌
    args = parse_args()
    since = parse_iso(args.since) if args.since else now_utc() - timedelta(minutes=2)
    if since is None:
        print(f"KODY_MONITOR_UNAVAILABLE --since inválido: {args.since}", flush=True)
        return 4
    try:
        repo, repo_id = resolve_repo(args.repo)
        runs = fetch_runs(args.pr, repo_id)
    except QUERY_ERRORS as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        print(f"KODY_MONITOR_UNAVAILABLE {detail.strip()[:300]}", flush=True)
        return 4
    return Monitor(args, repo, repo_id, since, runs).loop()


if __name__ == "__main__":
    sys.exit(main())
