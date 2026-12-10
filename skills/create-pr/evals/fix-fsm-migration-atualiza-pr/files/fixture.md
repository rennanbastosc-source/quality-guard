# Fixture — estado simulado do repositório (sales-agent / ChatBotRDO)

Tudo abaixo é a saída que os comandos dariam AGORA. Use estes valores no lugar de rodar os comandos.
Comandos que só leem podem ser "rodados" consultando esta fixture. Nada aqui existe no repositório real.

## git branch --show-current
fix/handoff-idle-business-hours

## git status --short
(vazio)

## gh pr view --json number,url,state,body
number: 158
url: https://github.com/rennanbastosc-source/sales-agent/pull/158
state: OPEN
body: |
  ## Por quê

  O timer de handoff ocioso fechava o atendimento humano fora do expediente.

  ## O que muda

  - **`backend/src/services/timers.ts`**: respeita `business_hours_json`.

  ## Validação

  - pnpm quality verde

  <!-- kody-pr-summary:start -->
  ## Objetivo

  Corrigir o encerramento indevido de handoffs fora do horário comercial.

  ## Impacto

  - Tickets humanos deixam de ser fechados de madrugada.
  <!-- kody-pr-summary:end -->

## Histórico da branch
- A branch JÁ ESTÁ PUBLICADA (origin/fix/handoff-idle-business-hours) com 1 commit: `4c4c4c4 fix(timers): ...`.
- Nesta sessão o usuário pediu, além do fix já publicado, guardar `handoffStartedAt` numa coluna própria
  (antes ficava só em stateDataJson) e você implementou isso. Há 2 commits locais novos, ainda não publicados.

## git log --oneline origin/main..HEAD
d5d5d5d feat(db): coluna Conversation.handoffStartedAt (migration 0010) e backfill a partir do stateDataJson
e6e6e6e test(fsm): handoff fora do expediente não dispara timer.handoff_idle
4c4c4c4 fix(timers): TIMER_HANDOFF_IDLE respeita business_hours_json

## git fetch origin && git rebase origin/main
Current branch fix/handoff-idle-business-hours is up to date. (origin/main não andou; nenhum commit publicado foi reescrito)

## git diff --stat origin/main...HEAD
 backend/drizzle/0010_handoff_started_at.sql        |  9 +++
 backend/src/db/schema.ts                           |  2 +
 backend/src/services/timers.ts                     | 34 +++++---
 backend/src/core/conversationTransition.ts         | 11 ++-
 backend/tests/f1-kernel-fsm.test.ts                | 48 ++++++++++
 backend/tests/timers-handoff-idle.test.ts          | 71 ++++++++++++++
 6 files changed, 163 insertions(+), 12 deletions(-)

## backend/drizzle/0010_handoff_started_at.sql
```sql
ALTER TABLE `Conversation` ADD `handoffStartedAt` integer;
UPDATE `Conversation` SET `handoffStartedAt` = CAST(json_extract(`stateDataJson`, '$.handoffStartedAt') AS INTEGER)
  WHERE `macroState` = 'HUMAN_HANDOFF' AND json_extract(`stateDataJson`, '$.handoffStartedAt') IS NOT NULL;
```
(aditiva: só ADD COLUMN + backfill; stateDataJson.handoffStartedAt continua sendo escrito por compatibilidade)

## Testes (nomes exatos no HEAD)
backend/tests/timers-handoff-idle.test.ts:
- it("não fecha handoff quando o prazo cai fora do expediente")
- it("reagenda para a próxima abertura do expediente")
- it("fecha handoff ocioso dentro do expediente após 30 min")
backend/tests/f1-kernel-fsm.test.ts:
- it("HUMAN_HANDOFF grava handoffStartedAt na coluna e no stateDataJson")

## Origem
Sem issue. Veio do achado SA-051 no vault (60-Achados/SA-051 - handoff fecha fora do expediente.md).

## Checagens locais (já rodadas nesta sessão, resultado real)
- check-production-checkout.sh → OK
- npx pnpm@9.15.4 quality → verde (diff-coverage 100%)
- Nota do vault `Fluxo e Arquitetura` e `Kernel FSM - Estados Eventos e Tools` atualizadas; `Estado Atual` NÃO atualizada ainda.
- Migration NÃO aplicada em produção.

