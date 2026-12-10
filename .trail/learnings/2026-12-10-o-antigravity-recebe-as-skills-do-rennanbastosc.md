---
title: "O Antigravity recebe as skills do plugin por links para o clone, não por cópia nem pelo importador de plugins dele"
author: Rennanbastosc-source
date: 2026-12-10
branch: feat/qgt-006
cost: { minutes: 16, tokens: 314367 }
id: l-2ba83584
scope: repo
status: active
src: agent
touches:
  - vault/60-Achados/_Achados-MOC.md
  - vault/60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel.md
  - vault/70-Todos/_Todos-MOC.md
  - vault/70-Todos/quality-guard/QGT-005 - Gate do repo cobrir os scripts Python do plugin.md
  - ".github/workflows/ci.yml"
  - README.md
  - pyproject.toml
  - requirements-dev.txt
  - scripts/quality.sh
  - skills/merge-pr/scripts/kody_progress.py
---

## Decided
O Antigravity lê skills globais de `~/.gemini/config/skills/<skill>/SKILL.md` (não de `~/.agents/skills/`, que é a pasta do Codex e do Omarchy). As três skills do plugin entram lá como links para `skills/` do clone canônico, criados por um script idempotente. Um `git pull` no clone atualiza o Antigravity, e os marcadores `<base da skill>/scripts/` continuam resolvendo pelo link.

## Tried and ruled out
- `agy plugin install <clone>`: ele importa plugin do Claude Code, mas copia tudo para `~/.gemini/config/plugins/<nome>`. Cada atualização exigiria reinstalar, que é a cópia divergente que o QGT-006 queria evitar.
- Links em `~/.agents/skills`: foi o arranjo antigo. Quando o QGT-004 moveu essas pastas para o backup, os links do Antigravity, que apontavam para lá, ficaram quebrados sem ninguém notar.

## Watch out
O hook de lembrete de commit é do Claude Code e não vai para o Antigravity. Lá valem o AGENTS.md e o CI.
O Codex ficou de fora (QGT-007) porque não está instalado nesta máquina; não deduza a pasta dele sem conferir no Codex instalado.

In the code: scripts/install-antigravity.sh (AGY_SKILLS_DIR troca o destino nos testes), tests/python/test_install_antigravity.py, README seção "Instalação". Doc do Antigravity: ~/.gemini/antigravity-cli/builtin/skills/agy-customizations/SKILL.md.
