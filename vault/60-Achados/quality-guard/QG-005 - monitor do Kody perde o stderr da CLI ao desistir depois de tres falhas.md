---
type: achado
id: QG-005
created: 2026-12-11
updated: 2026-12-11
project: "quality-guard"
module: "merge-pr"
severity: P2
category: observabilidade
status: aberto
verified: orquestrador
base_commit: "256ad24"
evidence:
  - "skills/merge-pr/scripts/kody_progress.py:473"
  - "skills/merge-pr/scripts/kody_progress.py:469"
issue: ""
pr: ""
tags:
  - achado
  - quality-guard
  - achado/P2
  - modulo/merge-pr
---

# QG-005 — monitor do Kody perde o stderr da CLI ao desistir depois de três falhas

## Problema
Quando `fetch_runs` falha três vezes seguidas com erro passageiro, `Monitor.loop` sai com 4 e imprime `KODY_MONITOR_UNAVAILABLE 3 consultas seguidas falharam: {exc}`. Para `subprocess.CalledProcessError`, `str(exc)` é só `Command '[...]' returned non-zero exit status 1.`: o motivo que a CLI `kodus` escreveu no stderr não aparece. O ramo de erro permanente, duas linhas acima, já imprime o stderr achatado numa linha; o de desistência ficou de fora.

Regra: o contrato do monitor (docstring de `kody_progress.py`) é emitir uma linha só no fim, "a do fim (ou o erro)", e a skill `merge-pr` (2.4) manda mostrar a mensagem ao usuário quando o monitor não roda. Impacto: o código de saída (4) continua certo e a skill segue sem o monitor; o operador só perde o texto do erro e não sabe por que a CLI falhou. Pesa mais desde a PR #10, porque 404, "not found" e "login" deixaram de ser erro permanente e passaram a cair justamente neste ramo.

## Como aconteceu
Na 3ª revisão do Kody na PR #10 (head `2840127`), em 2026-12-11, ficou aberta a thread `low` "Ramo de desistência imprime exc cru e perde o stderr detalhado" (https://github.com/rennanbastosc-source/quality-guard/pull/10#discussion_r4881878559). O usuário escolheu aceitar a thread, mergear (merge `256ad24`) e registrar o caso para depois.

**Executado** em 2026-12-11, com Python 3 local:

```text
$ python3 -c "import subprocess;e=subprocess.CalledProcessError(1,['kodus','pr','reviews','7'],stderr='HTTP 404: review not found\n');print(str(e))"
Command ['kodus', 'pr', 'reviews', '7'] returned non-zero exit status 1.
```

O `HTTP 404: review not found` do stderr não aparece. Esperado (pelo contrato acima e pelo ramo vizinho): `KODY_MONITOR_UNAVAILABLE 3 consultas seguidas falharam: HTTP 404: review not found`, numa linha.

## Contexto
O tratamento de erro do laço veio da PR #10 (threads do Kody): primeiro backoff com jitter e erro permanente (`bda3a19`), depois o padrão de erro permanente foi restrito a credencial/acesso recusado e a mensagem dele passou a sair numa linha (`2840127`). A decisão e a tentativa descartada estão no learning `.trail/learnings/2026-12-11-o-monitor-do-kody-so-desiste-rennanbastosc.md`.

O que não pode quebrar: a saída tem de continuar sendo **uma linha só** e o código continua 4. Para `TimeoutExpired` e `JSONDecodeError`, `stderr` não existe ou é vazio, então o fallback para `str(exc)` precisa ficar.

## Onde procurar
- `skills/merge-pr/scripts/kody_progress.py:472-474` (`Monitor.loop`): o `print` com `{exc}` cru, onde a correção cai.
- `skills/merge-pr/scripts/kody_progress.py:469` (`Monitor.loop`): o ramo de erro permanente, com o detalhe achatado a reaproveitar: `" ".join((getattr(exc, "stderr", "") or str(exc)).split())[:300]`.
- `skills/merge-pr/scripts/kody_progress.py` `main()`: o erro na partida monta o detalhe com `.strip()[:300]`, sem achatar; vale olhar junto (ver Lacunas).
- `tests/python/test_kody_progress.py:311` `test_tres_falhas_seguidas_no_laco_sai_4`: hoje usa `TimeoutExpired` e "não é json", sem stderr; só confere o prefixo da linha.
- `skills/merge-pr/SKILL.md` 2.4: descreve a saída 4 do monitor.

## Como testar
Reproduzir hoje (**executado**, saída em "Como aconteceu"): o `python3 -c` acima mostra o que vai para a linha.

Teste automatizado a criar, em `tests/python/test_kody_progress.py`, `test_desistencia_mostra_o_stderr_da_cli_numa_linha`: fila do `Kodus` com uma resposta boa (consumida pela partida) e três `CalledProcessError(1, ["kodus"], stderr="HTTP 502\n  Bad Gateway\n")`; asserção `lines[-1] == "KODY_MONITOR_UNAVAILABLE 3 consultas seguidas falharam: HTTP 502 Bad Gateway"` e `code == 4`. Rodar com `./scripts/quality.sh` (**não executado** para este teste, que ainda não existe).

## Como validar que foi resolvido
- [ ] O teste novo falha no `256ad24` e passa com a correção.
- [ ] `test_tres_falhas_seguidas_no_laco_sai_4` e `test_erro_permanente_no_laco_sai_4_sem_nova_tentativa` continuam passando sem mudança na asserção.
- [ ] A saída continua uma linha só, com o código 4.
- [ ] `./scripts/quality.sh` verde, com cobertura de 100%.

## Lacunas
- Se a mensagem de erro da CLI `kodus` sai no stderr ou no stdout: não executei a CLI com erro real nesta sessão. A sugestão do Kody usa `stderr or output`. Para coletar: rodar `kodus pr reviews 999999 --repo-id <id> --json` (PR inexistente) e ver em qual fluxo o texto sai.
- Se o erro na partida (`main()`) também deve achatar o detalhe: ele faz `.strip()[:300]` e pode imprimir várias linhas, mas não conferi um stderr multilinha real ali. Para coletar: o mesmo comando acima, sem login (`kodus logout` numa máquina de teste).

## Opções de correção
- **A:** extrair um helper `error_detail(exc)` (stderr, depois output, depois `str(exc)`, achatado e cortado em 300) e usá-lo nos três pontos (permanente, desistência, partida). Custo: mexe em `main()` também, e o teste de partida existente precisa conferir o texto.
- **B:** só trocar o `{exc}` do ramo de desistência pelo mesmo detalhe do ramo permanente. Custo: menor; deixa a partida como está.

## Histórico
- 2026-12-11: registrado pelo Claude Code no merge da PR #10, por decisão do usuário de aceitar a thread `low` e corrigir depois.
