---
type: todo
id: QGT-001
created: 2026-12-08
updated: 2026-12-13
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
O trabalho original era levar para o git, na branch `chore/vault-obsidian`, o marcador `.obsidian-vault.toml` e o vault `vault/`, com os cinco arquivos de configuração do Obsidian versionados: `app.json`, `appearance.json`, `core-plugins.json`, `community-plugins.json` e `plugins/mcp-server/manifest.json`. Esse requisito foi atendido pela PR #2, conforme registrado no [[10-Daily/2026-12-08|histórico de 2026-12-08]].

## Estado atual
O vault continua versionado em `vault/`, mas a pasta `vault/.obsidian/` agora fica fora do git por `vault/.gitignore`. O MCP local `vault`, servido por `bin/vault-router`, lê e grava diretamente no diretório do vault; o leitor humano é `bin/vault-viewer`. O setup atual não depende do app Obsidian, de porta, token, plugin MCP Server ou CLI `obsidian`.

## Por quê
Na época, o setup precisava chegar às worktrees e a outra máquina pelo repositório, para que o marcador e as notas do vault não ficassem apenas no checkout local nem se perdessem num `git clean`.

## Como saber que terminou
- Critério histórico cumprido: PR #2 foi mergeada em `main` e o conteúdo foi conferido na época com os cinco arquivos de configuração em `vault/.obsidian/`.
- Estado atual: `vault/.obsidian/` é ignorada pelo git; o acesso ao conteúdo do vault é feito pelo MCP local `vault` e pelo leitor `bin/vault-viewer`.

## Histórico
- 2026-12-08: criado. Commit, push e PR esperam autorização explícita do usuário.
- 2026-12-08: fazendo. O usuário autorizou abrir a PR do vault (branch `chore/vault-obsidian`).
- 2026-12-08: thread high do Kody na PR #2 (os arquivos de `.obsidian` já estavam no head `73a7159`; o texto do to-do é que não os listava). Lista explícita e limite do `main.js` acrescentados.
- 2026-12-08: feito. PR #2 mergeada (`acfe4e8`); `git ls-tree -r --name-only origin/main -- vault/.obsidian` conferido com os cinco arquivos.
