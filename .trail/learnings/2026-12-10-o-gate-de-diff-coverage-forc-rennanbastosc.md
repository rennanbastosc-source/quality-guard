---
title: O gate de diff coverage força o formato do git diff porque a config do usuário fazia ele aprovar sem verificar nada
author: Rennanbastosc-source
date: 2026-12-10
branch: kodySetup
cost: { minutes: 32, tokens: 123776 }
id: l-ebdeef2e
scope: repo
status: active
src: agent
touches:
  - templates/kody/kodus-config.yml
  - templates/js-ts/scripts/check-diff-coverage.mjs
  - tests/check-diff-coverage.test.mjs
  - README.md
  - SKILL.md
---

## Decided
O git diff do gate passa prefixos e formato explícitos (a/ b/, sem cor, sem diff externo, sem textconv). O parser só reconhece linhas "+++ b/". Qualquer config que mude isso faz o gate não achar nenhuma linha adicionada e sair 0: aprova sem verificar. Um teste de regressão liga essas configs no repo temporário, para falhar em qualquer máquina e não só na que tem a config.
O Kody (BYOK, pago por chamada, de 5 a 35 min por revisão) só revisa quando a skill merge-pr pede com `@kody start-review`, depois do CI verde. O kodus-config.yml de cada repo desliga a revisão automática. O review fica na nuvem, dentro da PR: os achados viram threads que a merge-pr confere antes do merge. A CLI do Kodus entra só para ler o andamento (monitor + ampulheta na statusline), nunca para revisar.
O resumo do Kody na descrição da PR foi desligado (summary.generatePRSummary false no escopo global do Kodus e no template), porque o padrão 'replace' reescrevia o corpo e o agente tinha que refazer o texto da PR. A saída foi desligar o resumo, porque não existe opção de mandá-lo para um comentário: as três opções (replace, concatenate, complement) escrevem na descrição, e o @changeSummary dos comentários só traz contagens. O automatedReviewActive também foi para false no escopo global, porque senão os repos sem kodus-config.yml continuavam revisando (e cobrando) a cada push.

## Tried and ruled out
- Tratar como teste instável ou de ambiente: as 5 falhas eram a mesma coisa (o gate saindo 0) e a main falhava igual. Era bug real do gate, não dos testes.
- Isolar os testes da config global (GIT_CONFIG_GLOBAL=/dev/null): esconderia o bug em vez de corrigir. Só serve para provar que o teste novo falha com o script antigo.
- O pre-push do Kody (`kodus hook install`): ele grava em .git/hooks e ignora core.hooksPath, então num repo com o pre-push do template nunca rodaria. Além disso pula o primeiro push de cada branch e revisaria (e cobraria) a cada push.
- O `kodus review` local no lugar do review da PR: os achados ficam só no terminal, não viram thread e a merge-pr não tem o que conferir.

## Watch out
O teste "passes when all added lines…" passava sem testar nada nessa máquina. Um teste verde que espera saída 0 não prova que o diff foi lido. O CI não pega o problema, porque roda com config limpa. Só máquinas de dev com diff.mnemonicPrefix, diff.noprefix, color.diff=always ou diff.external caem nele.

In the code: templates/js-ts/scripts/check-diff-coverage.mjs (collectAddedLines), tests/check-diff-coverage.test.mjs ("ignores user git config…"). A config que disparou: diff.mnemonicprefix=true em ~/.config/git/config, que gera "+++ w/...".
- Na CLI 0.4.22, `kodus pr reviews <N>` sem `--repo-id` volta vazio (o filtro por nome está quebrado na API). O repo-id é o id numérico do GitHub (`gh api repos/<owner>/<repo> --jq .id`).
- Enquanto a revisão roda, `reviewedCommitSha` fica null e só é preenchido no fim. Por isso a execução é escolhida pelo horário do pedido, e o check no head continua sendo a fonte de verdade.
- O estágio "Generalist Agent — investigating..." fica de 10 a 25 min sem mudar. Isso é normal, não é travamento.
- Alguns estágios vêm sem rótulo, em PascalCase (ResolveConfigStage, ValidateSuggestionsStage, AggregateResultsStage), e precisam ser traduzidos para texto legível.
- Revisão pulada aparece como execução `skipped`, com a mensagem "Automated Review is disabled". Isso confirma que o config está valendo.

In the code: templates/kody/kodus-config.yml, README seção 6. Fora do repo: ~/.agents/skills/merge-pr/scripts/kody_progress.py (passo 2.4 do SKILL.md) e ~/.claude/statusline/compose.cjs (statusLine com refreshInterval: 1).
- O kodus-config.yml é ignorado em silêncio se kodusConfigFileOverridesWebPreferences não estiver true no repo. Foi o que aconteceu no agentshop: o arquivo existia e mesmo assim cada push disparava uma revisão paga. Confira com `kodus config remote show <owner>/<repo>`, que mostra a origem de cada valor ("from kodus-config.yml").
- Repo renomeado continua no Kodus com o nome antigo, então `show` com o nome novo falha: o sales-agent aparece como rennanbastosc-source/chatbotrdo.

In the code: templates/kody/kodus-config.yml (bloco summary), README seção 6. Fora do repo: create-pr/SKILL.md (seção "Atualizar o corpo sem apagar blocos de bot").
