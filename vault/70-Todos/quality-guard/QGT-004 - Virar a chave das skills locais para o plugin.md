---
type: todo
id: QGT-004
created: 2026-12-08
updated: 2026-12-10
project: "quality-guard"
status: feito
priority: alta
due: ""
origin: "sessão de 2026-12-08 (investigação das skills para o plugin)"
tags:
  - todo
  - quality-guard
---

# QGT-004 — Virar a chave das skills locais para o plugin

## O quê
Depois do [[70-Todos/quality-guard/QGT-003 - Montar a estrutura do plugin com as tres skills|QGT-003]]:

1. instalar o plugin pelo marketplace local (escopo user);
2. remover do `~/.claude/settings.json` a entrada `PreToolUse` (matcher `Bash`) que chama `~/.agents/skills/quality-guard/scripts/commit_reminder.py`, senão o lembrete sai em dobro;
3. remover os symlinks `~/.claude/skills/{quality-guard,create-pr,merge-pr}`, senão cada skill aparece duas vezes;
4. decidir o que fica em `~/.agents/skills/` para Antigravity e Codex (que não leem plugins do Claude Code): symlink para `skills/` do plugin ou remoção;
5. decidir o destino do segundo clone `~/Documents/quality-guard` (ver [[60-Achados/quality-guard/QG-003 - README e skills locais citam caminhos e nomes que nao existem mais|QG-003]]).

## Por quê
Sem isso o plugin convive com as cópias antigas: skills duplicadas, hook duplicado e edição caindo na cópia errada.

## Como saber que terminou
- Lista de skills numa sessão nova mostra só as versões `quality-guard:*`.
- `~/.claude/settings.json` sem referência a `.agents/skills/quality-guard`.
- Um `git commit` de código recebe um único lembrete.

## Histórico
- 2026-12-08: criado. Itens 2 a 5 mexem em config global da máquina: pedir confirmação antes.
- 2026-12-10: **feito** (executado na máquina por outra sessão, com confirmação do usuário).
  1. Plugin instalado em escopo user pelo marketplace local `quality-guard-local`, apontando para a worktree `~/.herdr/worktrees/quality-guard/kodySetup` (branch `feat/qdg-003`, PR #7 não mergeada): escolha do usuário, para validar antes do merge. Conferido nesta sessão: `claude plugin list` → `quality-guard@quality-guard-local`, 0.1.0, `Scope: user`, `✔ enabled`, lido da worktree.
  2. Entrada `PreToolUse` do hook antigo removida do `~/.claude/settings.json` (backup em `~/.claude/settings.json.bak-qgt004`). Conferido: `grep -c "agents/skills/quality-guard" ~/.claude/settings.json` → 0; o backup existe.
  3. Symlinks `~/.claude/skills/{quality-guard,create-pr,merge-pr}` removidos. Conferido: `ls -la ~/.claude/skills/` sem esses nomes.
  4. Decisão do usuário: **remover** as cópias de `~/.agents/skills/{quality-guard,create-pr,merge-pr}` (movidas para `~/.agents/skills-bak-qgt004-2026-12-10`, conferido) e pensar depois numa instalação nativa para Antigravity e Codex → [[70-Todos/quality-guard/QGT-006 - Instalacao nativa das skills para Antigravity e Codex|QGT-006]]. Observação: continua existindo `~/.agents/skills/merge-pr-workspace` (não faz parte das três skills; não mexido).
  5. Decisão: o segundo clone `~/Documents/quality-guard` fica até ser seguro apagar, porque é o repo da worktree `kodySetup`.
  Critérios: numa sessão nova só aparecem `quality-guard:quality-guard`, `quality-guard:create-pr`, `quality-guard:merge-pr`, e um `git commit` de código recebe um único lembrete "🧪 quality-guard" (relato da sessão que executou; não reconferido aqui).
  **Pendente pós-merge da PR #7:** reapontar o marketplace `quality-guard-local` para `~/Documents/github/quality-guard`; remover a worktree `kodySetup` e o clone `~/Documents/quality-guard`.
