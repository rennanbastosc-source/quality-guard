---
title: "O Antigravity recebe as skills do plugin por links para o clone, não por cópia nem pelo importador de plugins dele"
author: Rennanbastosc-source
date: 2026-12-10
branch: feat/qgt-006
cost: { minutes: 50, tokens: 379390 }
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
Para saber em que repo o commit roda, o hook procura os `cd` e os subshells num texto em que o conteúdo entre aspas e o caractere depois de `\` foram trocados por `x`, mantendo o comprimento. A regex e a contagem de parênteses só enxergam o shell de verdade, e o argumento do `cd` é lido do texto original nas mesmas posições. O usuário pediu, na revisão do Kody da PR #8, para fechar a classe de casos (`cd` dentro de string, parêntese citado ou escapado) em vez de remendar um caso por rodada.

## Tried and ruled out
- `agy plugin install <clone>`: ele importa plugin do Claude Code, mas copia tudo para `~/.gemini/config/plugins/<nome>`. Cada atualização exigiria reinstalar, que é a cópia divergente que o QGT-006 queria evitar.
- Links em `~/.agents/skills`: foi o arranjo antigo. Quando o QGT-004 moveu essas pastas para o backup, os links do Antigravity, que apontavam para lá, ficaram quebrados sem ninguém notar.
- Mais regex para cada caso que o Kody achasse: cada rodada do Kody (paga, ~15 min) achava o próximo caso da mesma família.
- `shlex` com `punctuation_chars`: com `posix=True` ele tira as aspas e um `"("` citado vira o mesmo token que um `(` de verdade; com `posix=False` ele não trata escape (`\(`).
- Aceitar como limitação conhecida e registrar achado: o usuário preferiu corrigir.

## Watch out
O hook de lembrete de commit é do Claude Code e não vai para o Antigravity. Lá valem o AGENTS.md e o CI.
O Codex ficou de fora (QGT-007) porque não está instalado nesta máquina; não deduza a pasta dele sem conferir no Codex instalado.

In the code: scripts/install-antigravity.sh (AGY_SKILLS_DIR troca o destino nos testes), tests/python/test_install_antigravity.py, README seção "Instalação". Doc do Antigravity: ~/.gemini/antigravity-cli/builtin/skills/agy-customizations/SKILL.md.
A máscara não entende heredoc nem `$'...'`; o COMMIT_RE ainda roda no texto cru, então `git commit` dentro de heredoc continua disparando o lembrete (ver o learning do hook calado).

In the code: skills/quality-guard/scripts/commit_reminder.py (mask_quoted, closed_subshells, target_dir); tests/python/test_commit_reminder.py (test_cd_entre_aspas_ou_escapado_nao_e_comando e os casos "parênteses citados" em test_avalia_o_repo_para_onde_o_comando_vai). PR #8, commit f12d7e0.
