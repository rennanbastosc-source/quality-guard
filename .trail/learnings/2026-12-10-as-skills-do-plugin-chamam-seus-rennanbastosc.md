---
title: "As skills do plugin chamam seus scripts por marcador de caminho, não por caminho fixo nem variável de shell"
author: Rennanbastosc-source
date: 2026-12-10
branch: feat/qdg-003
cost: { minutes: 2, tokens: 51354 }
id: l-3c1cb18e
scope: repo
status: active
src: agent
touches:
  - README.md
---

## Decided
Dentro das skills, script do próprio plugin é chamado por `<base da skill>/scripts/<script>` (o diretório base que aparece ao carregar a skill), e script de outro plugin por um marcador da raiz dele, explicado uma vez no texto. Assim a skill funciona em checkout, worktree, cache de plugin ou outra máquina.

## Tried and ruled out
- Caminho fixo (`~/.agents/skills/...`, `~/Documents/github/...`): quebra quando o plugin é instalado do cache ou de outro clone. Foi a causa do drift QG-003.
- Definir uma variável (`DC=...`) num bloco e usar `"$DC"` nos seguintes: cada chamada do Bash do agente abre um shell novo, então a variável chega vazia.

## Watch out
O `drift_check.py` é do plugin obsidian-full-sb, que é dependência opcional: sem ele, a skill tem de dizer que a conferência de drift não rodou, não pular calada.

In the code:
- skills/merge-pr/SKILL.md, seção 1: `python3 <base da skill>/scripts/pr_facts.py <N>`
- skills/create-pr/SKILL.md e skills/merge-pr/SKILL.md: `python3 <obsidian-full-sb>/scripts/drift_check.py ...`, com `<obsidian-full-sb>` = `<base da skill vault-docs>/../..`
- hooks/hooks.json usa `${CLAUDE_PLUGIN_ROOT}`, que só é expandido nos hooks e manifestos, não no texto das skills.
