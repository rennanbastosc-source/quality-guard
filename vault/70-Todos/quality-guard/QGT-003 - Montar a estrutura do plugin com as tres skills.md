---
type: todo
id: QGT-003
created: 2026-12-08
updated: 2026-12-08
project: "quality-guard"
status: aberto
priority: alta
due: ""
origin: "sessão de 2026-12-08 (investigação das skills para o plugin)"
tags:
  - todo
  - quality-guard
---

# QGT-003 — Montar a estrutura do plugin com as três skills

## O quê
No repo `quality-guard`, no molde do `obsidian-full-sb`:

- `.claude-plugin/plugin.json` e `marketplace.json` (marketplace local `directory`);
- `skills/quality-guard/`, `skills/create-pr/`, `skills/merge-pr/` com `SKILL.md`, `evals/` e `scripts/` trazidos de `~/.agents/skills/` (sem `__pycache__`);
- `hooks/hooks.json` registrando `commit_reminder.py` (`PreToolUse`, matcher `Bash`) com `${CLAUDE_PLUGIN_ROOT}`;
- caminhos absolutos das skills trocados: `~/.agents/skills/merge-pr/scripts/pr_facts.py` (merge-pr) passa a ser relativo ao plugin; `~/Documents/github/obsidian-full-sb/scripts/drift_check.py` (create-pr, merge-pr) documentado como dependência do plugin obsidian-full-sb;
- `templates/` e `.github/workflows/quality.yml` continuam onde estão (consumidores de `quality.yml@v1`).

## Por quê
As três skills hoje vivem só em `~/.agents/skills`, sem git. Virando plugin, ficam versionadas, com revisão por PR e instalação reproduzível.

## Como saber que terminou
- `claude plugin install` do marketplace local lista `quality-guard:quality-guard`, `quality-guard:create-pr`, `quality-guard:merge-pr`.
- O hook do plugin dispara o lembrete "🧪 quality-guard" num commit de código.
- `grep -rn "\.agents/skills" skills/` sem resultado.
- Corrige de passagem o [[60-Achados/quality-guard/QG-003 - README e skills locais citam caminhos e nomes que nao existem mais|QG-003]] (README e evals).

## Histórico
- 2026-12-08: criado. Depende do [[70-Todos/quality-guard/QGT-002 - Decidir qual quality-guard entra no plugin|QGT-002]] para a skill quality-guard.
