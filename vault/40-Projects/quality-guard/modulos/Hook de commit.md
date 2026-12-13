---
type: project
created: 2026-12-11
updated: 2026-12-13
status: active
project: "quality-guard"
module: "hook-commit"
verified_against: "efbba0e"
covers:
  - "hooks/hooks.json"
  - "skills/quality-guard/scripts/commit_reminder.py"
  - "tests/python/test_commit_reminder.py"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/hook-commit
---

# Hook de commit

## Objetivo
Hook `PreToolUse` (matcher `Bash`) do Claude Code que lembra a [[Skill quality-guard]] **antes** de um `git commit` que leva código. Recusa a primeira tentativa para um mesmo conteúdo e deixa passar a segunda. Não é portão nem recibo: não confere se os testes rodaram (`skills/quality-guard/scripts/commit_reminder.py:1`). O CI continua sendo o portão.

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `hooks/hooks.json` | registra o hook no plugin: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/quality-guard/scripts/commit_reminder.py"`, timeout 10 s |
| `commit_reminder.py:29` | `STATE`: `~/.cache/quality-guard/reminded.json`, último conteúdo lembrado por repositório |
| `commit_reminder.py:30` | `COMMIT_RE`: acha `git [-C x] [-c k=v] commit` no comando |
| `commit_reminder.py:31` | `DOC_RE`: `vault/`, `.obsidian-vault.toml` na raiz, `*.md`, `*.mdx`, `*.txt` não contam como código |
| `commit_reminder.py:68` | `mask_quoted`: esconde aspas e comentários antes de procurar `cd` (ponto do [[60-Achados/quality-guard/QG-004 - hook commit_reminder trata hash no meio de palavra como comentario\|QG-004]]) |
| `commit_reminder.py:102` | `closed_subshells`: `cd` dentro de `( … )` fechado antes do commit não vale |
| `commit_reminder.py:114` | `target_dir`: diretório em que o commit roda (os `cd` e o `-C`), ou `None` quando só executando o shell daria para saber |
| `commit_reminder.py:146` | `add_pathspecs`: caminhos de um `git add` no mesmo comando |
| `commit_reminder.py:164` | `commit_scope`: arquivos que o commit leva e a impressão digital (`write-tree`, mais o diff do `add`/`-a` quando há) |
| `commit_reminder.py:194` | `main`: lê o JSON do hook, decide e imprime `permissionDecision: deny` com a mensagem |
| `tests/python/test_commit_reminder.py` | testes do hook (cobertura de 100% exigida pelo [[Gate e CI do repo]]) |

## Fluxos
JSON do hook no stdin → sem `git commit`, sai 0 calado → `target_dir` resolve o repo-alvo (não resolveu: calado) → `commit_scope` lista os arquivos → só docs: calado → impressão digital igual à do estado: deixa passar → senão grava o estado e recusa com "🧪 quality-guard: este commit leva N arquivo(s) de código…".

## Invariantes e cuidados
- Alvo não resolvível deixa o hook **calado**; avaliar o cwd recusaria commit com arquivos de outro repo ([[60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel\|QG-002]]). Mesma decisão no learning do trail "O hook de lembrete da quality-guard fica calado…".
- O hook lê o **texto** do comando com regex: um heredoc que contenha `git commit` também casa.
- Qualquer exceção ao ler o stdin sai 0: o hook nunca pode travar o Bash do agente.
- A mensagem cita os entrypoints de cada projeto (`commit_reminder.py:231`); mantenha-a em linha com a [[Skill quality-guard]].
- Só o Claude Code lê o hook; Antigravity e Codex não ([[Plugin e instalacao]]).

## Relacionados
- [[Skill quality-guard]] · [[Gate e CI do repo]] · [[Plugin e instalacao]]
