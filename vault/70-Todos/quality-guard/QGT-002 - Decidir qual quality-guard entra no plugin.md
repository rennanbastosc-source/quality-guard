---
type: todo
id: QGT-002
created: 2026-12-08
updated: 2026-12-08
project: "quality-guard"
status: feito
priority: alta
due: ""
origin: "sessão de 2026-12-08 (investigação das skills para o plugin)"
tags:
  - todo
  - quality-guard
---

# QGT-002 — Decidir qual quality-guard entra no plugin

## O quê
Escolher entre o `SKILL.md` genérico da raiz do repo (~45 linhas, template) e a skill local `~/.agents/skills/quality-guard` (específica do sales-agent e do agentshop, com tabela de projetos, classificação do diff e o hook de commit), ou uma fusão. Recomendação da investigação: a local, com a parte por projeto separada (tabela ou `references/`), substituindo o `SKILL.md` da raiz.

## Por quê
As duas têm o mesmo nome e conteúdo diferente; o plugin só pode ter uma `quality-guard`. A decisão define o README e os evals.

## Como saber que terminou
Decisão do usuário registrada aqui no histórico, e o [[70-Todos/quality-guard/QGT-003 - Montar a estrutura do plugin com as tres skills|QGT-003]] desbloqueado para essa parte.

## Histórico
- 2026-12-08: criado; aguardando decisão do usuário.
- 2026-12-08: feito. O usuário escolheu a skill local (`~/.agents/skills/quality-guard`); ela substitui o `SKILL.md` genérico da raiz no plugin.
