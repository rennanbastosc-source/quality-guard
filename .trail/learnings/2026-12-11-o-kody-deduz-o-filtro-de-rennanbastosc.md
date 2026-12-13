---
title: "O Kody deduz o filtro de extensões de uma rule pelos exemplos e pelo texto, então mudar o alcance pede uma rule nova"
author: Rennanbastosc-source
date: 2026-12-11
branch: chore/kody-rules-backup
cost: { minutes: 2, tokens: 6046 }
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

Quando o hook de drift pede para conferir uma nota depois de um commit de código, a nota sobe `verified_against` para o SHA curto desse commit e vai num commit seguinte, só com a nota. Assim é porque o SHA do commit de código precisa existir antes de a nota apontar para ele. Os dois saem no mesmo push, então o Kody continua com uma revisão só por rodada.

## Tried and ruled out
- `kodus rules update` com `--repo-id global --path '**/*'` e texto novo: não serve porque o Kody mantém os exemplos antigos (a CLI não edita exemplos) e restringe a rule por eles. Uma rule de guards ficou só para shell e uma de auth só para JS/TS.
- Recriar sem exemplos e achar que isso basta: no teste de restauração de 2026-12-11, a versão antiga da rule de migrations, sem exemplos e com o texto antigo, foi restrita a 10 extensões por causa do texto.
- Juntar a nota ao commit de código com `git commit --amend`: falha porque o amend troca o SHA, e o `verified_against` passa a apontar para um commit que não existe mais. O `drift_check.py commits` continua acusando a nota, e o pre-push recusa o push.

## Watch out
- Com 10 rules ativas (limite do plano free), toda rule criada nasce `paused` + `lockedByPlan` e não tira nenhuma ativa do lugar. Serve para testar uma restauração sem afetar revisões, mas uma restauração de verdade precisa pausar antes as rules que vão sair.
- O filtro é calculado segundos depois de criar e só aparece no `kodus rules view --json`. Confira antes de dar o trabalho por encerrado.
- Mexa nas rules só quando o check `Kody Code Review` de todas as PRs abertas estiver `completed`, senão uma revisão em andamento pega a suite pela metade.
- `git commit ... && git push` numa mesma chamada do Bash é recusado mesmo com a nota no commit, porque o hook de drift de antes do push avalia o HEAD de antes do comando. Rode o commit e o push em chamadas separadas.

In the code: templates/kody/rules-backups/README.md (passo a passo para restaurar e o registro do teste);
`python3 ~/Documents/github/obsidian-full-sb/scripts/drift_check.py commits --range origin/main..HEAD`; `transport --to <worktree> --note "<trecho>" --apply`; frontmatter `verified_against:` das notas em `vault/40-Projects/quality-guard/modulos/`.
