---
type: todo
id: QGT-005
created: 2026-12-08
updated: 2026-12-10
project: "quality-guard"
status: feito
priority: media
due: ""
origin: "sessão de 2026-12-08 (investigação das skills para o plugin)"
tags:
  - todo
  - quality-guard
---

# QGT-005 — Gate do repo cobrir os scripts Python do plugin

## O quê
Hoje o gate do repo é só `node --test` (`.github/workflows/ci.yml`, Ubuntu e Windows). Com o plugin entram `commit_reminder.py` (`skills/quality-guard/scripts/`), `pr_facts.py` e `kody_progress.py` (`skills/merge-pr/scripts/`), sem teste nenhum. Criar um entrypoint único (ex.: `scripts/quality.sh`: `node --test` + `ruff` com C901 ≤ 15 + `pytest`) e chamá-lo no CI. Primeiros testes: os casos do [[60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel|QG-002]] e o parse do `pr_facts.py` com respostas do `gh` gravadas em fixture.

## Por quê
O repo que distribui o checklist de qualidade não pode ter código sem teste; e os hooks rodam em toda sessão, então regressão ali atrapalha todos os projetos.

## Como saber que terminou
- `./scripts/quality.sh` verde localmente e no CI.
- Teste com `diff.mnemonicPrefix` forçado do [[60-Achados/quality-guard/QG-001 - diff-coverage do template da falso verde com diff.mnemonicPrefix|QG-001]] incluso.

## Histórico
- 2026-12-08: criado.
- 2026-12-10: escopo ampliado com `skills/merge-pr/scripts/kody_progress.py`, que entrou no plugin na PR #7 e não estava listado (conferido com `ls skills/*/scripts/` na worktree `kodySetup`, head `75f67d0`).
- 2026-12-10: fazendo, na branch `feat/qgt-005` (worktree `~/.herdr/worktrees/quality-guard/gatePython`), commit `1dcd3ef`. `./scripts/quality.sh` verde localmente: `node --test` 20/20 (com `diff.mnemonicprefix=true` na config global desta máquina, o teste "ignores user git config…" do QG-001 incluso), ruff sem erro e 100 testes Python com 100% de linhas e branches. Corrige junto o [[60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel|QG-002]]. Falta o CI da PR (Ubuntu e Windows) e o merge para virar `feito`.
- 2026-12-10: feito, com a PR #8 mergeada (merge `b0c1783`, 10:50 BRT, head `7657f40`). CI verde em Ubuntu e Windows. `./scripts/quality.sh` passou com 124 testes Python e 100% de linhas e branches. O Kody revisou em 4 rodadas, e a thread que ficou aberta virou o [[60-Achados/quality-guard/QG-004 - hook commit_reminder trata hash no meio de palavra como comentario|QG-004]].
