---
title: O monitor do Kody só desiste na hora quando a credencial ou o acesso são recusados; qualquer outra falha é tentada de novo com espera crescente
author: Rennanbastosc-source
date: 2026-12-11
branch: feat/kody-statusline
cost: { minutes: 22, tokens: 133121 }
id: l-f470cf02
scope: repo
status: active
src: agent
touches:
  - skills/merge-pr/scripts/kody_progress.py
  - tests/python/test_kody_progress.py
---

## Decided
Erro "permanente" (sai 4 sem nova tentativa) é só credencial ou acesso recusado, lido no stderr da CLI: 401, 403, unauthorized, forbidden, not logged in, ou o executável ausente. Todo o resto é tratado como passageiro: até 3 tentativas seguidas, com espera exponencial e jitter, e o teto aplicado depois do jitter (a espera nunca passa dele).

## Tried and ruled out
Incluir 404, "not found" e "login" no padrão (primeira correção da thread do Kody na PR #10): aparecem em falha passageira, como o Kody ainda sem a execução recém-pedida ou erro de DNS. Sair na primeira delas tirava a statusline e a linha final da revisão inteira. O próprio Kody apontou isso na revisão seguinte.

## Watch out
Olhe só o stderr: o stdout pode trazer o JSON da resposta com números como 403 em qualquer campo. A mensagem de erro impressa tem de ficar numa linha só (o contrato do monitor é emitir uma linha no fim), então o stderr é achatado antes do print.

In the code: skills/merge-pr/scripts/kody_progress.py — PERMANENT_ERROR, permanent_error(), backoff(), BACKOFF_CAP = 300, FAILURES_BEFORE_GIVING_UP = 3, Monitor.loop(); testes em tests/python/test_kody_progress.py (test_permanent_error, test_backoff_tem_teto).
