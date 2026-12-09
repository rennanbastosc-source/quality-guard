---
type: todo
id: QGT-004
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
