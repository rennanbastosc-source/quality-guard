---
type: todo
id: QGT-006
created: 2026-12-10
updated: 2026-12-10
project: "quality-guard"
status: fazendo
priority: media
due: ""
origin: "decisão do usuário em 2026-12-10 no [[70-Todos/quality-guard/QGT-004 - Virar a chave das skills locais para o plugin|QGT-004]]"
tags:
  - todo
  - quality-guard
---

# QGT-006 — Instalação nativa das skills para Antigravity e Codex

## O quê
Definir e documentar como o Antigravity e o Codex recebem as três skills do plugin (`quality-guard`, `create-pr`, `merge-pr`) a partir de `skills/` do repo, sem cópia manual divergente: por exemplo um script de instalação que cria links em `~/.agents/skills/` apontando para o clone, ou o mecanismo nativo de cada ferramenta, se existir. Resultado esperado: as duas ferramentas enxergam as skills de novo, vindas do repo versionado, e o README explica o passo.

## Por quê
No [[70-Todos/quality-guard/QGT-004 - Virar a chave das skills locais para o plugin|QGT-004]] (2026-12-10) o usuário escolheu remover as cópias de `~/.agents/skills/{quality-guard,create-pr,merge-pr}` (movidas para `~/.agents/skills-bak-qgt004-2026-12-10`) em vez de deixar symlinks, e pensar depois numa instalação nativa. Antigravity e Codex não leem plugins do Claude Code, então hoje estão sem essas skills.

Contexto: o plugin está na PR #7 (https://github.com/rennanbastosc-source/quality-guard/pull/7, branch `feat/qdg-003`), ainda não mergeada; instalado no Claude Code pelo marketplace local `quality-guard-local`, que aponta para a worktree `~/.herdr/worktrees/quality-guard/kodySetup`. Depois do merge o marketplace volta para `~/Documents/github/quality-guard`. As skills chamam seus scripts por `<base da skill>/scripts/` e o `drift_check.py` por `<obsidian-full-sb>/scripts/drift_check.py`: a instalação para as outras ferramentas precisa preservar a resolução desses marcadores.

## Como saber que terminou
- Numa sessão nova do Antigravity e do Codex as três skills aparecem e os scripts delas rodam a partir do clone do repo.
- O README descreve a instalação para essas ferramentas.
- Decidido o destino do backup `~/.agents/skills-bak-qgt004-2026-12-10` (apagar ou manter).

## Histórico
- 2026-12-10: criado a partir da decisão do usuário no QGT-004.
- 2026-12-10: escopo reduzido ao Antigravity por decisão do usuário; o Codex não está instalado nesta máquina (não há binário `codex` no PATH, só `~/.codex` com os hooks do ai-memory) e foi para o [[70-Todos/quality-guard/QGT-007 - Instalacao das skills do plugin para o Codex|QGT-007]].
- 2026-12-10: achado ao investigar: `~/.gemini/config/skills/{quality-guard,create-pr,merge-pr}` eram links para `~/.agents/skills/<skill>`, pastas que foram para o backup no QGT-004, então o Antigravity estava com os três links quebrados (`ls -la ~/.gemini/config/skills`). O Antigravity lê skills globais de `~/.gemini/config/skills/` (doc embutida `~/.gemini/antigravity-cli/builtin/skills/agy-customizations`), não de `~/.agents/skills/`.
- 2026-12-10: fazendo, na branch `feat/qgt-006` (worktree `~/.herdr/worktrees/quality-guard/agySkills`, empilhada na `feat/qgt-005`). Decisão do usuário: links para o clone, por `scripts/install-antigravity.sh` (idempotente, corrige link quebrado, nunca sobrescreve pasta de verdade, `--check` e `--uninstall`). Descartado `agy plugin install`: copia o plugin para `~/.gemini/config/plugins` e cada atualização exigiria reinstalar. Falta: rodar o script a partir do clone principal depois do merge e conferir numa sessão nova do Antigravity.
- 2026-12-10: backup `~/.agents/skills-bak-qgt004-2026-12-10` apagado por decisão do usuário. Antes, `diff -rq` contra `skills/` do clone: só existiam nele os `__pycache__`; os demais arquivos eram versões antigas das mesmas skills (caminhos fixos do QG-003, `$body` reaproveitado entre blocos), já corrigidas na PR #7.
- 2026-12-10: PR #9 mergeada (merge `b0fcec5`, 11:18 BRT). No clone principal, `scripts/install-antigravity.sh` corrigiu os três links (antes apontavam para `~/.agents/skills/<skill>`, quebrados), e o `--check` deu ok nas três, apontando para `~/Documents/github/quality-guard/skills/<skill>`. Para virar `feito`, falta o usuário abrir uma sessão nova do Antigravity e confirmar que as três skills aparecem. O Codex ficou no QGT-007.
