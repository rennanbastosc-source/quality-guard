#!/usr/bin/env python3
"""Hook PreToolUse (Bash) do Claude Code: lembra a skill quality-guard antes de um
`git commit` que leva código.

Como funciona:
- Comando sem `git commit` → sai calado (0 ms de efeito).
- Commit só de documentação (`vault/`, `.obsidian-vault.toml` na raiz, `*.md`, `*.mdx`, `*.txt`) → sai calado.
- Commit com código → na PRIMEIRA tentativa para aquele conjunto exato de mudanças, recusa
  o comando com o lembrete (permissionDecision=deny). O agente roda a quality-guard e tenta
  de novo; a segunda tentativa com o mesmo conteúdo passa sem conferir nada.

Não é portão nem recibo: o hook não verifica se os testes rodaram nem se passaram. Só garante
que o lembrete chegue ANTES do commit (um aviso depois do commit já feito não serve). O CI
continua sendo o portão. Mudou o conteúdo do commit, o lembrete volta uma vez.

Estado: ~/.cache/quality-guard/reminded.json (último conteúdo lembrado por repositório).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

STATE = Path.home() / ".cache" / "quality-guard" / "reminded.json"
COMMIT_RE = re.compile(r"(?:^|[;&|(]\s*|\s)git(?:\s+-C\s+\S+|\s+-c\s+\S+)*\s+commit(?![-\w])")
DOC_RE = re.compile(r"(^vault/|^\.obsidian-vault\.toml\Z|\.(md|mdx|txt)$)", re.I)
ADD_RE = re.compile(r"\bgit(?:\s+-C\s+\S+|\s+-c\s+\S+)*\s+add\b([^;&|]*)")
# `cd` com ou sem argumento, seguido de qualquer coisa (`&&`, `||`, `;`, `|`, `)`, redirecionamento).
CD_RE = re.compile(r"(?:^|[;&|(\n]\s*)cd(?:\s+(\"[^\"]+\"|'[^']+'|[^\s;&|()<>]+))?(?=[\s;&|()<>]|$)")
GIT_C_RE = re.compile(r"\s-C\s+(\"[^\"]+\"|'[^']+'|\S+)")
WIDE_ADD ={"-A", "--all", "-u", "--update", ".", ":/", "*"}


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def expand(word: str, local: dict[str, str]) -> str:
    """Expande ~, variáveis atribuídas no próprio comando (`W=/x; cd $W`) e do ambiente."""
    word = re.sub(r"\$\{?(\w+)\}?", lambda m: local.get(m.group(1), m.group(0)), word)
    return os.path.expanduser(os.path.expandvars(word))


def resolve(word: str, local: dict[str, str], base: Path) -> Path | None:
    """Pasta apontada por um argumento de `cd`/`-C`; None se só o shell saberia resolver."""
    try:
        word = shlex.split(word)[0]
    except (ValueError, IndexError):
        return None
    word = expand(word, local)
    if "$" in word or "`" in word:     # `$(mktemp -d)`, variável vazia: não dá sem executar
        return None
    p = Path(word)
    p = p if p.is_absolute() else base / p
    return p if p.is_dir() else None


WORD_START = set(" \t\n;&|()<>")


def mask_quoted(text: str) -> str:
    """`text` com o mesmo comprimento, trocando por `x` o que o shell não executa como estrutura:
    conteúdo entre aspas (`'…'`, `"…"`, `$'…'`), o caractere depois de `\\` e comentário (`#` em
    início de palavra até o fim da linha). `\\` seguido de quebra de linha junta as linhas e vira
    espaço. As posições batem com `text`, então o argumento do `cd` é lido do original."""
    out: list[str] = []
    quote = ""                 # "", "'", '"' ou "$'" (aceita escape, como "…")
    escaped = comment = False
    for i, ch in enumerate(text):
        prev = text[i - 1] if i else "\n"
        if comment:
            comment = ch != "\n"
            out.append(ch if ch == "\n" else "x")
        elif escaped:
            escaped = False
            if ch == "\n":                    # continuação de linha: o `\\` e a quebra somem
                out[-1] = " "
            out.append(" " if ch == "\n" else "x")
        elif ch == "\\" and quote != "'":
            escaped = True
            out.append(ch)
        elif quote:
            closes = ch == quote[-1]
            quote = "" if closes else quote
            out.append(ch if closes else "x")
        elif ch == "#" and prev in WORD_START:
            comment = True
            out.append("x")
        else:
            quote = ("$'" if ch == "'" and prev == "$" else ch) if ch in "\"'" else ""
            out.append(ch)
    return "".join(out)


def closed_subshells(text: str) -> list[tuple[int, int]]:
    """Trechos `( … )` que abrem e fecham dentro de `text`: o que roda neles não vaza para fora."""
    opened: list[int] = []
    closed: list[tuple[int, int]] = []
    for i, ch in enumerate(text):
        if ch == "(":
            opened.append(i)
        elif ch == ")" and opened:
            closed.append((opened.pop(), i))
    return closed


def target_dir(command: str, cwd: str) -> Path | None:
    """Diretório onde o commit roda, ou None quando não dá para saber sem executar o shell.

    Aplica, em ordem, os `cd` que vêm antes do commit no mesmo nível de shell (um `cd` dentro
    de `( … )` que fecha antes do commit morre com o subshell) e depois o `-C <dir>` da própria
    chamada do commit. `cd` sem argumento vai para a home.
    Alvo não resolvível deixa o hook calado: avaliar o cwd recusaria o commit com arquivos de
    outro repo (QG-002), e o CI continua sendo o portão.
    """
    commit = COMMIT_RE.search(command)
    # Corta no `git` do commit, não no início do match: o match engole o `;`/`&` anterior,
    # que o CD_RE precisa ver depois do `cd`.
    head = command[:commit.start() + commit.group(0).index("git")] if commit else command
    local = {k: shlex.split(v)[0] if v[:1] in "\"'" else v
             for k, v in re.findall(r"(?:^|[;&\s(])(\w+)=(\"[^\"]*\"|'[^']*'|[^\s;&]+)", head)}
    here: Path | None = Path(cwd or ".")
    shell = mask_quoted(head)
    closed = closed_subshells(shell)
    for m in CD_RE.finditer(shell):
        at = m.start() + m.group(0).index("cd")   # o match começa no `(`/`;` que precede o cd
        if any(start < at < end for start, end in closed):
            continue
        here = resolve(head[m.start(1):m.end(1)] if m.group(1) else "~", local, here)
        if here is None:
            return None
    for m in GIT_C_RE.finditer(commit.group(0) if commit else ""):
        here = resolve(m.group(1), local, here)
        if here is None:
            return None
    return here


def add_pathspecs(command: str) -> list[str] | None:
    """Caminhos dos `git add` do comando; None quando algum add pega a árvore toda
    (`.`, `-A`, `-u`, `:/`) ou não dá para ler os argumentos."""
    paths: list[str] = []
    for m in ADD_RE.finditer(command):
        try:
            words = shlex.split(m.group(1))
        except ValueError:
            return None
        if any(w in WIDE_ADD for w in words):
            return None
        args = [w for w in words if not w.startswith("-")]
        if not args:
            return None
        paths += args
    return paths


def commit_scope(repo: Path, command: str, cwd: Path | None = None) -> tuple[list[str], str]:
    """Arquivos que o commit vai levar e uma impressão digital do conteúdo deles."""
    staged = git(repo, "diff", "--cached", "--name-only", "-z").split("\0")
    fingerprint = git(repo, "write-tree").strip()
    all_flag = re.search(r"\bcommit\b[^;&|]*\s(-a\b|--all\b|-\w*a\w*\b)", command)
    # `git add … && git commit` no mesmo comando: o hook roda antes do add, então o que vai
    # ser preparado ainda não está no índice. Com caminhos explícitos, pergunta ao git só por
    # eles (pasta e glob incluídos); com `.`/`-A`/`-u`, aproxima pela árvore toda.
    if ADD_RE.search(command):
        specs = add_pathspecs(command)
        if specs is None:
            staged += git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
            all_flag = True
        else:
            where = cwd or repo
            prefix = git(where, "rev-parse", "--show-prefix").strip()
            for args in (("ls-files", "--others", "--exclude-standard", "-z"),
                         ("diff", "--name-only", "-z", "--relative")):
                out = git(where, *args, "--", *specs).split("\0")
                staged += [prefix + f for f in out if f]
            fingerprint += hashlib.sha1(git(where, "diff", "--", *specs).encode()).hexdigest()
    if all_flag:
        unstaged = git(repo, "diff", "--name-only", "-z").split("\0")
        staged += unstaged
        others = git(repo, "ls-files", "--others", "--exclude-standard")
        fingerprint += hashlib.sha1((git(repo, "diff") + others).encode()).hexdigest()
    files = sorted({f for f in staged if f})
    return files, fingerprint


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")   # Windows: pipe em cp1252 não imprime o 🧪
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    command = (data.get("tool_input") or {}).get("command", "")
    if not COMMIT_RE.search(command):
        return 0
    repo_dir = target_dir(command, data.get("cwd", ""))
    if repo_dir is None:
        return 0
    top = git(repo_dir, "rev-parse", "--show-toplevel").strip()
    if not top:
        return 0
    repo = Path(top)
    files, fp = commit_scope(repo, command, repo_dir)
    code = [f for f in files if not DOC_RE.search(f)]
    if not code:
        return 0

    state = {}
    try:
        state = json.loads(STATE.read_text())
    except Exception:
        pass
    key = str(repo)
    if state.get(key) == fp:
        return 0                      # já lembrado para este mesmo conteúdo: segue
    state[key] = fp
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1))

    shown = ", ".join(code[:8]) + (f" (+{len(code) - 8})" if len(code) > 8 else "")
    reason = (
        f"🧪 quality-guard: este commit leva {len(code)} arquivo(s) de código ({shown}). "
        "Antes de commitar, siga a skill quality-guard: checklist de testes e complexidade "
        "sobre o diff e o entrypoint de verificação uma vez nesta árvore (sales-agent: "
        "`npx pnpm@9.15.4 quality`; agentshop-cowork-discord e quality-guard: `./scripts/quality.sh`). Se ela já rodou para este mesmo conteúdo nesta sessão, "
        "é só repetir o commit: este lembrete aparece uma vez por conteúdo e não confere nada."
    )
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # hook nunca derruba o turno
        print(f"quality-guard hook: {e}", file=sys.stderr)
        sys.exit(0)
