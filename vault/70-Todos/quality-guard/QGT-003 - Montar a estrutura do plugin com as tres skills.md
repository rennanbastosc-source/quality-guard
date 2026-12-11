---
type: todo
id: QGT-003
created: 2026-12-08
updated: 2026-12-11
project: "quality-guard"
status: feito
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
- 2026-12-10: **feito**, na PR #7 (https://github.com/rennanbastosc-source/quality-guard/pull/7, branch `feat/qdg-003`, head `75f67d0`), **ainda não mergeada** (`gh pr view 7` → `state: OPEN`, `mergedAt: null`; revisão do Kody em andamento). Entrou: `.claude-plugin/plugin.json` e `marketplace.json` (marketplace `quality-guard-local`); `skills/{quality-guard,create-pr,merge-pr}/` trazidas de `~/.agents/skills` (scripts: `quality-guard/scripts/commit_reminder.py`, `merge-pr/scripts/pr_facts.py` e `merge-pr/scripts/kody_progress.py`); `hooks/hooks.json` registrando o `commit_reminder.py` via `${CLAUDE_PLUGIN_ROOT}`; caminhos fixos trocados por `<base da skill>/scripts/` e `<obsidian-full-sb>/scripts/drift_check.py`; evals sem `obsidian-second-brain`; `SKILL.md` da raiz removido; README descrevendo o plugin; `.gitignore` novo. Verificado: `grep -rn "\.agents/skills\|Documents/quality-guard\|obsidian-second-brain" skills/` vazio na worktree `~/.herdr/worktrees/quality-guard/kodySetup` (conferido nesta sessão); `claude plugin validate .` passa e `node --test` 20/20 (relato da sessão que fez a PR); `claude plugin list` mostra `quality-guard@quality-guard-local` 0.1.0, escopo user, habilitado (conferido nesta sessão); numa sessão nova aparecem só `quality-guard:quality-guard`, `quality-guard:create-pr`, `quality-guard:merge-pr` e um `git commit` de código recebe um único lembrete "🧪 quality-guard" (relato da sessão do [[70-Todos/quality-guard/QGT-004 - Virar a chave das skills locais para o plugin|QGT-004]]). Status `feito` por decisão do usuário antes do merge; se a PR #7 for fechada sem merge, reabrir.
- 2026-12-11: PR #7 mergeada em `5ff6f14` (2026-12-10T05:57:50Z; `gh pr view 7 --json state,mergeCommit` → `MERGED`). Status `feito` confirmado.
