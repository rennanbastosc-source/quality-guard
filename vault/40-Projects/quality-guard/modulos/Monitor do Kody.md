---
type: project
created: 2026-12-11
updated: 2026-12-13
status: active
project: "quality-guard"
module: "monitor-kody"
verified_against: "aa16785"
covers:
  - "skills/merge-pr/scripts/kody_progress.py"
  - "tests/python/test_kody_progress.py"
  - "tests/python/fixtures/kodus_pr7.json"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/monitor-kody
---

# Monitor do Kody

## Objetivo
Acompanha uma revisão automática do Kody iniciada por um push na PR, ou uma revisão manual pedida como fallback com `@kody start-review`, e mostra o progresso **só na statusline** do Claude Code, para não acordar o agente no meio de outro trabalho. A sessão recebe uma linha só, a do fim (ou o erro). Estima o tempo pela faixa de tamanho do diff que o Kody vai revisar.

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `kody_progress.py:40` | `STATE_DIR`: `~/.cache/kody-monitor/` (ou `KODY_MONITOR_DIR`); um JSON por PR que a statusline (`~/.claude/statusline/compose.cjs`, fora do repo) desenha |
| `kody_progress.py:55` | `SEED`: mediana e p80 do tempo por faixa de linhas revisadas, de 74 revisões em 4 repos; `SEED_ALL` sem tamanho; `HISTORY_MIN = 8` |
| `kody_progress.py:112` | `fetch_runs`: `kodus pr reviews <N> --repo-id <id> --json --limit 10` (por id porque o filtro por nome da CLI 0.4.22 devolve vazio) |
| `kody_progress.py:117` | `permanent_error`: só credencial/acesso recusado (401, 403, unauthorized, forbidden, not logged in no stderr) ou `kodus` ausente |
| `kody_progress.py:126` | `backoff`: exponencial com jitter, teto `BACKOFF_CAP` = 300 s aplicado depois do jitter |
| `kody_progress.py:135` | `pick_run`: a execução mais recente iniciada desde `--since` (o commit revisado só aparece no fim) |
| `kody_progress.py:147` | `review_size`: PR inteira na primeira revisão; do último commit revisado até o head nas incrementais |
| `kody_progress.py:181` | `load_history`/`record_history`: histórico local em `history.jsonl`, que substitui o `SEED` da faixa com 8 ou mais revisões |
| `kody_progress.py:200` | `estimate` e `:214` `pace`: "faltam ~N min · costuma levar X, até Y" |
| `kody_progress.py:268` | `describe`: status, fase e estágios de uma execução |
| `kody_progress.py:300` | `Narrator`: frases por fase (preparo, análise do agente, publicação) |
| `kody_progress.py:335` | `State`: grava o JSON da statusline de forma atômica e o apaga se o monitor for interrompido |
| `kody_progress.py:410` | `Monitor`: `publish` grava o estado (e narra com `--narrate`), `finish` imprime a linha final, `loop` consulta a cada `--interval` |
| `kody_progress.py:486` | `main`: resolve o repo, primeira consulta (falhou: sai 4), roda o laço |
| `tests/python/test_kody_progress.py` | testes com a saída real do `kodus pr reviews 7 --json` gravada em `tests/python/fixtures/kodus_pr7.json` |

## Fluxos
Push na PR (ou pedido manual de fallback) → `kody_progress.py <N> --since <horário do push ou pedido>` em segundo plano → mede o diff e escolhe a estimativa → a cada 20 s consulta o `kodus`, grava o estado (a statusline lê) → execução terminou: grava o histórico, imprime `[Kody #N] ✅ concluído em … · commit … · …` e sai. Códigos de saída: 0 concluída, 2 pulada, 1 erro do Kody, 3 timeout (1 h), 4 CLI indisponível.

## Invariantes e cuidados
- Silencioso durante a revisão: qualquer `print` a mais acorda o agente. Saída de erro numa linha só. `--narrate` é para cliente sem statusline (Antigravity).
- Erro permanente só em credencial ou acesso recusado: 404, "not found" e "login" aparecem em falha passageira (learning do trail "O monitor do Kody só desiste na hora…"). Ao desistir depois de 3 falhas a mensagem ainda perde o stderr: [[60-Achados/quality-guard/QG-005 - monitor do Kody perde o stderr da CLI ao desistir depois de tres falhas\|QG-005]].
- Os fatos do `pr_facts.py` continuam sendo a fonte de verdade do check no head; o monitor escolhe a execução pelo horário.
- Cobertura de 100% exigida pelo [[Gate e CI do repo]].

## Relacionados
- [[Skill merge-pr]] · [[Gate e CI do repo]]
