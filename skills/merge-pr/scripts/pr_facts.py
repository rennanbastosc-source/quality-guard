#!/usr/bin/env python3
"""Coleta, só lendo, os fatos que o pipeline do merge-pr precisa sobre uma PR.

Uso: pr_facts.py [N] [--repo dono/nome] [--kody-login kody-ai]
Sem N, usa a PR da branch atual. Imprime JSON. Nunca escreve nada no GitHub nem no git
(só `git fetch` do remoto, que é leitura).

Saída (chaves principais):
  pr            número, título, url, estado, draft, base, head, head_sha, labels, autor, fork
  default_branch branch padrão do repo
  base_check    behind (commits da base que faltam no head), merge_state (GitHub), mergeable
  checks        lista {name, kind, state} do head_sha; resumo pending/failed/passed
  kody          status do check do Kody no head_sha, threads não resolvidas do Kody
                (com severidade, arquivo, linha, título e se é do head atual) e comentários
                de resumo do Kody; head_committed_at, review_requests (@kody start-review/review
                na PR, com after_head e force) e needs_request (o head ainda não tem revisão
                concluída, em curso nem pedida: é preciso pedir uma)
  touches       migration, backend/worker/infra (deploy do worker), vault, arquivos
"""
import argparse
import json
import re
import subprocess
import sys

SEVERITY_RE = re.compile(r"severity_level-(critical|high|medium|low)", re.I)
REQUEST_RE = re.compile(r"@kody\s+(start-review|review)\b", re.I)
TITLE_RE = re.compile(r"\*\*(.+?)\*\*")


def run(*args, check=True):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def gh_json(*args):
    out = run("gh", *args)
    return json.loads(out) if out.strip() else None


def main():
    sys.stdout.reconfigure(encoding="utf-8")   # Windows: pipe em cp1252 não imprime emoji dos resumos
    ap = argparse.ArgumentParser()
    ap.add_argument("number", nargs="?")
    ap.add_argument("--repo")
    ap.add_argument("--kody-login", default="kody-ai")
    a = ap.parse_args()

    repo = a.repo or run("gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner").strip()
    owner, name = repo.split("/")
    fields = ("number,title,url,state,isDraft,baseRefName,headRefName,headRefOid,labels,author,"
              "isCrossRepository,mergeStateStatus,mergeable")
    view = ["pr", "view"] + ([a.number] if a.number else []) + ["--repo", repo, "--json", fields]
    p = gh_json(*view)
    n, sha = p["number"], p["headRefOid"]
    default_branch = run("gh", "repo", "view", repo, "--json", "defaultBranchRef",
                         "-q", ".defaultBranchRef.name").strip()

    # Base atual? Compara pelo próprio GitHub (funciona sem checkout local).
    cmp = gh_json("api", f"repos/{repo}/compare/{p['baseRefName']}...{sha}")
    behind = cmp.get("behind_by") if cmp else None

    # Checks do head: check runs + commit statuses (o Kody aparece como check run).
    runs = gh_json("api", f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
    statuses = gh_json("api", f"repos/{repo}/commits/{sha}/status")["statuses"]
    checks = []
    for c in runs:
        state = c["conclusion"] if c["status"] == "completed" else "pending"
        checks.append({"name": c["name"], "kind": "check_run", "app": (c.get("app") or {}).get("slug"), "state": state})
    for s in statuses:
        checks.append({"name": s["context"], "kind": "status", "app": None,
                       "state": {"success": "success", "pending": "pending"}.get(s["state"], "failure")})
    ok_states = {"success", "neutral", "skipped"}
    summary = {
        "pending": [c["name"] for c in checks if c["state"] == "pending"],
        "failed": [c["name"] for c in checks if c["state"] not in ok_states | {"pending"}],
        "passed": [c["name"] for c in checks if c["state"] in ok_states],
    }

    # Kody: check no head + threads não resolvidas + resumos.
    kody_check = next((c for c in checks if "kody" in c["name"].lower()), None)
    # skipped/neutral no Kody = ele não revisou (ex.: BYOK sem chave). Não é aprovação.
    kody_reviewed = bool(kody_check) and kody_check["state"] == "success"
    q = """query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){
      reviewThreads(first:100){nodes{isResolved isOutdated path line originalLine
        comments(first:1){nodes{author{login} body commit{oid} originalCommit{oid} url}}}}}}}"""
    data = gh_json("api", "graphql", "-f", f"query={q}", "-f", f"o={owner}", "-f", f"r={name}", "-F", f"n={n}")
    threads = []
    for t in data["data"]["repository"]["pullRequest"]["reviewThreads"]["nodes"]:
        c = (t["comments"]["nodes"] or [None])[0]
        if not c or not c["author"] or a.kody_login not in c["author"]["login"]:
            continue
        sev = SEVERITY_RE.search(c["body"])
        title = TITLE_RE.search(c["body"])
        commit = (c.get("originalCommit") or c.get("commit") or {}).get("oid", "")
        threads.append({
            "resolved": t["isResolved"], "outdated": t["isOutdated"],
            "severity": sev.group(1).lower() if sev else "unknown",
            "path": t["path"], "line": t["line"] or t["originalLine"],
            "title": title.group(1) if title else c["body"][:120],
            "on_head": commit == sha, "commit": commit[:7], "url": c["url"],
        })
    # Paginado: numa PR com mais de 100 comentários, o pedido de revisão mais recente fica
    # nas páginas seguintes, e sem ele o needs_request pediria outra revisão paga.
    pages = gh_json("api", "--paginate", "--slurp", f"repos/{repo}/issues/{n}/comments?per_page=100") or []
    comments = [c for page in pages for c in page]
    summaries = [{"created_at": c["created_at"], "head": c["body"].strip().splitlines()[0][:100]}
                 for c in comments if a.kody_login in c["user"]["login"]]
    # Pedidos de revisão (@kody start-review / @kody review). Com a revisão automática desligada
    # (kodus-config.yml), o Kody só roda quando alguém pede; cada pedido é uma chamada paga (BYOK).
    # head_committed_at muda a cada push, inclusive no rebase: pedido depois dele já cobre o head.
    head_committed_at = gh_json("api", f"repos/{repo}/commits/{sha}")["commit"]["committer"]["date"]
    requests = [{"created_at": c["created_at"], "user": c["user"]["login"],
                 "force": "--force" in c["body"], "after_head": c["created_at"] >= head_committed_at}
                for c in comments
                if a.kody_login not in c["user"]["login"] and REQUEST_RE.search(c["body"])]
    kody_pending_or_requested = (bool(kody_check) and kody_check["state"] == "pending") or any(
        r["after_head"] for r in requests)

    # gh pr view corta em 100 arquivos; a API paginada não.
    files = run("gh", "api", "--paginate", f"repos/{repo}/pulls/{n}/files?per_page=100",
                "--jq", ".[].filename").splitlines()
    touches = {
        "migration": any(f.startswith(("backend/drizzle/", "backend/src/db/schema.ts")) for f in files),
        "worker_deploy": any(f.startswith(("backend/", "worker/", "infra/")) for f in files),
        "vault": any(f.startswith("vault/") for f in files),
        "only_vault_or_docs": bool(files) and all(f.startswith("vault/") or f.endswith(".md") for f in files),
        "files": len(files),
    }

    print(json.dumps({
        "repo": repo, "default_branch": default_branch,
        "pr": {"number": n, "title": p["title"], "url": p["url"], "state": p["state"], "draft": p["isDraft"],
               "base": p["baseRefName"], "head": p["headRefName"], "head_sha": sha,
               "labels": [lb["name"] for lb in p["labels"]], "author": p["author"]["login"],
               "fork": p["isCrossRepository"]},
        "base_check": {"behind": behind, "merge_state": p["mergeStateStatus"], "mergeable": p["mergeable"]},
        "checks": {"summary": summary, "all": checks},
        "kody": {"check": kody_check, "reviewed": kody_reviewed, "unresolved": [t for t in threads if not t["resolved"]],
                 "resolved_count": sum(t["resolved"] for t in threads), "summaries": summaries,
                 "head_committed_at": head_committed_at, "review_requests": requests,
                 "needs_request": not kody_reviewed and not kody_pending_or_requested},
        "touches": touches,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # o agente lê o erro; não mascare com saída parcial
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        sys.exit(1)
