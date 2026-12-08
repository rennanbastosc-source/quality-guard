---
type: todo
id: QGT-001
created: 2026-12-08
updated: 2026-12-08
project: "quality-guard"
status: fazendo
priority: alta
due: ""
origin: "sessão de 2026-12-08 (setup do obsidian-full-sb no quality-guard)"
tags:
  - todo
  - quality-guard
---

# QGT-001 — Commitar o setup do vault no repo

## O quê
Levar para o git, numa branch `chore/vault-obsidian` com PR: `.obsidian-vault.toml` e `vault/` (Home, MOCs, achados QG-001 a QG-003, to-dos, `Todos.base`, `.obsidian` sem `data.json`/`main.js`/`styles.css`, que o `vault/.gitignore` já exclui).

## Por quê
Hoje o setup só existe no checkout local (arquivos não rastreados). Sem commit, o marcador não chega a worktrees nem a outra máquina, e os achados se perdem num `git clean`.

## Como saber que terminou
- PR mergeada em `main` com os arquivos acima e sem `vault/.obsidian/plugins/*/data.json`.
- `git status --short` limpo no checkout principal depois do pull.

## Histórico
- 2026-12-08: criado. Commit, push e PR esperam autorização explícita do usuário.
- 2026-12-08: fazendo. O usuário autorizou abrir a PR do vault (branch `chore/vault-obsidian`).
