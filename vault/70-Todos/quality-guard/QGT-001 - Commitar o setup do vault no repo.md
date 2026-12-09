---
type: todo
id: QGT-001
created: 2026-12-08
updated: 2026-12-08
project: "quality-guard"
status: feito
priority: alta
due: ""
origin: "sessão de 2026-12-08 (setup do obsidian-full-sb no quality-guard)"
tags:
  - todo
  - quality-guard
---

# QGT-001 — Commitar o setup do vault no repo

## O quê
Levar para o git, numa branch `chore/vault-obsidian` com PR: `.obsidian-vault.toml` e `vault/` (Home, MOCs, achados QG-001 a QG-003, to-dos, `Todos.base`) com o `.obsidian` versionável:

- `vault/.obsidian/app.json`, `appearance.json`, `core-plugins.json`;
- `vault/.obsidian/community-plugins.json`, com `mcp-server` habilitado;
- `vault/.obsidian/plugins/mcp-server/manifest.json`.

Ficam fora, pelo `vault/.gitignore`: `plugins/*/data.json` (porta e token do MCP Server), `plugins/*/main.js` e `styles.css` (código do plugin, reinstalável), `workspace*.json`, `graph.json` e `themes/`.

Limite: sem `main.js` e `data.json` no git, um clone novo tem o plugin listado mas não o código nem a porta. Nessa máquina é preciso instalar o MCP Server pelo Obsidian (Plugins da comunidade) e configurar uma porta livre entre 27123 e 27130, além de liberar o vault em `trusted_vaults`.

## Por quê
Hoje o setup só existe no checkout local (arquivos não rastreados). Sem commit, o marcador não chega a worktrees nem a outra máquina, e os achados se perdem num `git clean`.

## Como saber que terminou
- PR mergeada em `main` com os arquivos acima e sem `vault/.obsidian/plugins/*/data.json`.
- `git ls-tree -r --name-only origin/main -- vault/.obsidian` lista os cinco arquivos de `.obsidian` acima.
- `git status --short` limpo no checkout principal depois do pull.

## Histórico
- 2026-12-08: criado. Commit, push e PR esperam autorização explícita do usuário.
- 2026-12-08: fazendo. O usuário autorizou abrir a PR do vault (branch `chore/vault-obsidian`).
- 2026-12-08: thread high do Kody na PR #2 (os arquivos de `.obsidian` já estavam no head `73a7159`; o texto do to-do é que não os listava). Lista explícita e limite do `main.js` acrescentados.
- 2026-12-08: feito. PR #2 mergeada (`acfe4e8`); `git ls-tree -r --name-only origin/main -- vault/.obsidian` conferido com os cinco arquivos.
