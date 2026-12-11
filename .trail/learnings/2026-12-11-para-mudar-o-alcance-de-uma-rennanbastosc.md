---
title: "Para mudar o alcance de uma Kody Rule, crie uma nova em vez de atualizar a antiga"
author: Rennanbastosc-source
date: 2026-12-11
branch: chore/kody-rules-backup
cost: { minutes: 1, tokens: 1740 }
id: l-ce75a7c7
scope: repo
status: replaced
src: agent
---

## Decided
Quando uma Kody Rule precisa valer para outro conjunto de arquivos (por exemplo, passar de um repo só para global, em qualquer linguagem), a rule é criada de novo, sem exemplos, e a antiga é pausada. Isso porque uma rule criada sem exemplos ficou sem filtro de extensões e roda em todo arquivo.

## Tried and ruled out
`kodus rules update` com `--repo-id global --path '**/*'` e um texto novo, sem dependência de linguagem. Não serviu porque o Kody manteve os exemplos antigos (a CLI não edita exemplos) e deduziu deles um filtro de extensões. Uma rule de deploy guard ficou só para `.sh/.bash/.zsh/.ksh`, uma de auth só para JS/TS e uma de migrations sem Python e Ruby. As rules que foram atualizadas e não tinham exemplos ficaram sem filtro.

## Watch out
- O plano free aceita 10 rules ativas. Pause uma antes de criar, senão a nova nasce com `lockedByPlan` e não roda.
- O filtro (`fileScope.extensions` no `kodus rules view --json`) é recalculado segundos depois de criar ou atualizar. Confira antes de dar o trabalho por encerrado, porque ele não aparece em nenhum outro lugar.
- Mexa nas rules só quando o check `Kody Code Review` de todas as PRs abertas estiver `completed`, senão uma revisão em andamento pode pegar a suite pela metade.

In the code: templates/kody/rules-backups/ (snapshots limpos e o README com o passo a passo para restaurar).
