---
title: "O Kody deduz o filtro de extensões de uma rule pelos exemplos e pelo texto, então mudar o alcance pede uma rule nova"
author: Rennanbastosc-source
date: 2026-12-11
branch: chore/kody-rules-backup
cost: { minutes: 1, tokens: 4602 }
id: l-3573c778
scope: repo
status: active
replaces: l-ce75a7c7
src: agent
touches:
  - templates/kody/rules-backups/README.md
---

## Decided
Para mudar o alcance de uma Kody Rule (de um repo só para global, em qualquer linguagem), a rule é criada de novo, sem exemplos, com o texto terminando em "This rule is language-agnostic: apply it to every source, script, configuration, SQL and CI file...", e a antiga é pausada. Isso porque o Kody deduz um filtro de extensões (`fileScope.extensions`) dos exemplos e também do texto, e com essa frase as rules recriadas ficaram sem filtro.

## Tried and ruled out
- `kodus rules update` com `--repo-id global --path '**/*'` e texto novo: não serve porque o Kody mantém os exemplos antigos (a CLI não edita exemplos) e restringe a rule por eles. Uma rule de guards ficou só para shell e uma de auth só para JS/TS.
- Recriar sem exemplos e achar que isso basta: no teste de restauração de 2026-12-11, a versão antiga da rule de migrations, sem exemplos e com o texto antigo, foi restrita a 10 extensões por causa do texto.

## Watch out
- Com 10 rules ativas (limite do plano free), toda rule criada nasce `paused` + `lockedByPlan` e não tira nenhuma ativa do lugar. Serve para testar uma restauração sem afetar revisões, mas uma restauração de verdade precisa pausar antes as rules que vão sair.
- O filtro é calculado segundos depois de criar e só aparece no `kodus rules view --json`. Confira antes de dar o trabalho por encerrado.
- Mexa nas rules só quando o check `Kody Code Review` de todas as PRs abertas estiver `completed`, senão uma revisão em andamento pega a suite pela metade.

In the code: templates/kody/rules-backups/README.md (passo a passo para restaurar e o registro do teste).
