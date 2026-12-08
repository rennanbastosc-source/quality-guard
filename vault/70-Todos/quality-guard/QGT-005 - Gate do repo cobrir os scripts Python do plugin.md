---
type: todo
id: QGT-005
created: 2026-12-08
updated: 2026-12-08
project: "quality-guard"
status: aberto
priority: media
due: ""
origin: "sessão de 2026-12-08 (investigação das skills para o plugin)"
tags:
  - todo
  - quality-guard
---

# QGT-005 — Gate do repo cobrir os scripts Python do plugin

## O quê
Hoje o gate do repo é só `node --test` (`.github/workflows/ci.yml`, Ubuntu e Windows). Com o plugin entram `commit_reminder.py` e `pr_facts.py`, sem teste nenhum. Criar um entrypoint único (ex.: `scripts/quality.sh`: `node --test` + `ruff` com C901 ≤ 15 + `pytest`) e chamá-lo no CI. Primeiros testes: os casos do [[60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel|QG-002]] e o parse do `pr_facts.py` com respostas do `gh` gravadas em fixture.

## Por quê
O repo que distribui o checklist de qualidade não pode ter código sem teste; e os hooks rodam em toda sessão, então regressão ali atrapalha todos os projetos.

## Como saber que terminou
- `./scripts/quality.sh` verde localmente e no CI.
- Teste com `diff.mnemonicPrefix` forçado do [[60-Achados/quality-guard/QG-001 - diff-coverage do template da falso verde com diff.mnemonicPrefix|QG-001]] incluso.

## Histórico
- 2026-12-08: criado.
