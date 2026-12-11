---
type: learning
created: 2026-12-10
updated: 2026-12-10
status: seedling
project: "achei-b2b"
source: "Leitura de oitedi/achei-b2b (staging @ d473eb38, ci.yml e lib/scripts/ci_spec_selection.rb), rulesets e runs pela API do GitHub, sessão de 2026-12-10"
tags:
  - learning
  - ci
  - github-actions
  - ruleset
  - gate
---

# CI seletivo roda a suíte inteira só na aprovação, e o ruleset precisa exigir um status próprio

> [!summary] Em uma frase
> Um job `plan` barato decide, a cada evento, se o CI roda a suíte inteira, só os specs do diff ou nada. A garantia antes do merge vem de um **status de commit próprio** (`suite-inteira`) que nasce `pending` e só fecha verde com a suíte inteira. Exigir no ruleset os checks dos jobs condicionais (`coverage`, `search_integration`) **não protege**, porque o GitHub conta job pulado como verde.

Estudo do CI do `achei-b2b` (Rails, cerca de 115 mil exemplos em 8 shards, runners próprios em GKE via ARC), para servir de base a um CI parecido em outro repo. Só leitura: nada foi disparado nem alterado no repo de origem.

## Contexto: o problema que o desenho resolve

- **Custo:** a suíte inteira rodava a cada push, em média **3,3 execuções por branch**. Só a da última versão aprovada importa para o merge.
- **Sinal:** o push precisa de feedback rápido. A suíte inteira, em 8 shards, é cara e lenta para isso.
- **Garantia:** o código que entra na `staging` precisa ter passado na suíte inteira **no commit exato** que vai para o merge.

A solução separa o **roteamento** (job `plan`: o que rodar) do **bloqueio** (status `suite-inteira` mais o ruleset: o que pode ser mergeado).

## Arquitetura

```mermaid
flowchart TD
    E[Evento: push de PR, review enviada ou disparo manual] --> P{job plan}
    P -->|full| R[rubocop] --> T8[test: 8 shards] --> C[coverage, gate de 75%]
    P -->|full| S[search_integration]
    P -->|diff: spec_files| T1[test: 1 shard, só os specs do diff]
    P -->|skip| N[nada roda]
    P -.grava status pending.-> ST[(status suite-inteira no commit)]
    C --> SS[suite_status]
    S --> SS
    SS -.fecha verde ou vermelho.-> ST
    ST --> RS{ruleset da staging}
```

Jobs fora do roteamento: `scan_ruby` (brakeman e bundler-audit), `scan_js` (importmap e yarn audit) e `scan_secrets` (gitleaks só nos commits da PR) rodam pelo próprio `if:` de evento, sem depender do `plan`.

## O job `plan` em detalhe

Arquivo: `.github/workflows/ci.yml`, job `plan`. Runner leve (2 CPUs), limite de 5 minutos.

### Gatilhos e filtro

- Abertura, novo push ou reabertura de PR; review enviada (`pull_request_review: submitted`); disparo manual.
- `if:` do job: review que **não** é aprovação, ou review em PR fechada, pula o `plan` e, com ele, todo o resto. O run inteiro fica `skipped`.

### Passos

1. **Checkout com `fetch-depth: 2`:** traz o merge da PR e o primeiro pai, que é a base. O diff `HEAD^1..HEAD` é só o da PR, mesmo que a base tenha andado.
2. **Ruby e `gh`:** o `gh` só é instalado em runner próprio, porque a imagem do ARC não o traz.
3. **Decisão do modo:** começa em `diff`.

| Evento | Situação | Modo |
|---|---|---|
| Disparo manual | sempre | **full** |
| Aprovação | PR de promoção (staging → main) | **skip** |
| Aprovação | `coverage` e `search_integration` já verdes neste commit | **skip** |
| Aprovação | qualquer outro caso | **full** |
| Push de PR | PR de promoção | **full** |
| Push de PR | PR já aprovada | **full** |
| Push de PR | qualquer outro caso | **diff** |

   - **"PR já aprovada"** (`approved()`): vale a última review decisiva de cada revisor (APPROVED, CHANGES_REQUESTED ou DISMISSED), com `--paginate`. Comentário depois da aprovação não a tira. O push em PR já aprovada roda tudo, senão o código que vai para o merge nunca passaria pela suíte.
   - **"Já verde neste commit"** (`suite_passed()`): pega o check-run mais recente de `coverage` e de `search_integration` no SHA do head, **ignorando os `skipped`**. Sem esse filtro, cada review de comentário criaria um check pulado mais novo e esconderia a suíte verde. Só o resultado no commit decide: uma aprovação anterior não prova nada, porque a suíte dela pode ter sido cancelada.
   - **Falha fechada:** cada chamada à API fica numa linha própria, com `set -eo pipefail`. Dentro de `[ "$(...)" ]` uma falha passaria calada e cairia no modo mais barato.

4. **Seleção de specs no modo `diff`:** `git diff --name-only HEAD^1 HEAD | ruby lib/scripts/ci_spec_selection.rb`. É Ruby puro, sem Rails, roda antes de qualquer `bundle install`. Devolve `ALL` (e o modo vira full) quando:
   - o diff toca arquivo **global**: `Gemfile*`, `.ruby-version`, `.rspec`, `db/`, `config/`, `spec/support|factories|fixtures|cassettes/`, os helpers de spec, `spec/ci_timings.json`, `app/**/application_*.rb`, `bin/ci/`, o próprio script ou o `ci.yml`;
   - um arquivo de código **não tem spec correspondente** pelo nome. A regra é "na dúvida, roda tudo", porque pular o `test` deixaria o push verde sem rodar nada;
   - aparece um `.md` em `app/` ou `lib/` (templates de prompt, que são código);
   - a seleção, somada pelos tempos de `spec/ci_timings.json` (spec sem tempo conhecido vale a mediana), passa de **1/8 do tempo da suíte**, que não cabe num shard só.

   Mapeamento por nome:
   - `app/controllers/x_controller.rb`: spec de controller e spec de request, nos três nomes que o repo usa;
   - `app/views/x/y`: spec de view mais os specs do controller;
   - `app/**/x.rb`: `spec/**/x_spec.rb`; `lib/x.rb`: `spec/lib/x_spec.rb`;
   - `docs/`, `.github/`, `.claude/`, `.md` fora de app/lib: entram só os specs que **citam** o nome ou o diretório do arquivo (lidos sem as linhas de comentário, em UTF-8 explícito porque o runner roda em locale C);
   - `.trail/`: ignorado;
   - se o diff tem código, entram também os specs de guarda de `spec/architecture/**` (cerca de 8 s).

   O próprio script admite que o mapeamento é heurístico: model alterado roda o spec do model, não os request specs que o usam. Quem cobre o resto é a suíte inteira na aprovação.

5. **Saídas:** `full` (true/false), `spec_files` (lista separada por espaço) e `search` (true no modo full ou se a lista tem spec em `spec/integration/search/`, porque sem o OpenSearch do `search_integration` esse spec só daria pending e passaria verde sem testar nada).

6. **Status `suite-inteira`:** só em PR para a `staging`. Gravado no SHA do head com o `github.token`:
   - PR do Dependabot: `success` ("não roda a suíte", ver abaixo);
   - modo full: `pending`, "Suíte inteira rodando";
   - aprovação que pulou: `success`, "já verde neste commit";
   - push em modo diff: `pending`, "Roda a suíte inteira na aprovação da PR".

   `pending` segura o merge sem pintar a PR de vermelho.

### Quem consome as saídas

| Job | Condição | Observação |
|---|---|---|
| `rubocop` | `!cancelled()` e, em aprovação, só com `full` | aprovação com suíte já verde não gasta runner com lint |
| `test` | `full` ou `spec_files` não vazio | depende do `rubocop` para falhar cedo; 8 shards com `full` e `CI_USE_MATRIX=true`, senão 1 shard com `CI_SPEC_FILES` |
| `search_integration` | `search == true` | OpenSearch real |
| `coverage` | só com `full` | com os specs do diff a cobertura sairia baixa e o gate de 75% reprovaria toda PR |
| `suite_status` | `always()`, `full`, base `staging` | fecha o status: verde se `coverage` e `search_integration` passaram, vermelho se não; cancelado não grava nada |

`test` e `search_integration` pulam também em PR do Dependabot (62 de 63 runs vermelhos no boot do Rails, sem sinal) e em novo push na PR de promoção (eram 218 runs e 12% dos minutos; o código já passou na PR de origem).

O `red-ci-merge-alert.yml` repete a mesma regra dos check-runs para decidir se alerta depois do merge.

### Concorrência

Grupo por PR, com exceções para não perder trabalho:
- push novo **cancela** a suíte da aprovação em andamento (o código mudou);
- aprovação **não cancela** o push: entra na fila, espera e depois pula se a suíte já passou;
- review que não aprova, review na PR de promoção e rerun (`run_attempt > 1`) ganham **grupo próprio**. O GitHub guarda um só pendente por grupo; no grupo comum, uma review de comentário tomaria a vaga do push e o head mais novo ficaria sem scans;
- a PR de promoção nunca cancela: a suíte roda uma vez, na abertura, e precisa terminar.

## O furo: o ruleset não exige o status

Conferido pela API em 2026-12-10. O ruleset ativo **"staging: aprovação + suíte verde"** (id 28952229) exige:
- 1 aprovação, com `dismiss_stale_reviews_on_push: false` e `require_last_push_approval: false`;
- os checks `coverage` e `search_integration` (GitHub Actions, integration 15368), com `strict: false`;
- **não** exige `suite-inteira`.

Ordem dos fatos em 2026-12-07: o ruleset foi atualizado pela última vez às 17:09 UTC; o commit `e9fb6cb9` ("ci: status suite-inteira no commit da PR, para a ruleset da staging exigir") é das 17:16 UTC. O passo seguinte, trocar os checks no ruleset, não foi feito. O comentário do `ci.yml` descreve o estado pretendido, não o real.

**Por que importa.** O próprio comentário do workflow parte da regra do GitHub de que job pulado por condição reporta sucesso no check obrigatório. Então:
1. A PR é aprovada, a suíte inteira roda e fica **vermelha**.
2. Alguém comenta. A review de comentário dispara o workflow, o `plan` pula e `coverage` e `search_integration` ganham um check-run `skipped` mais novo.
3. A aprovação continua valendo, e os checks obrigatórios aparecem como aprovados. O merge passaria com a suíte vermelha.

O mesmo vale se o `plan` falhar numa aprovação (erro de API): `test`, `coverage` e `search_integration` ficam pulados.

> [!warning] Lacuna
> **Não testei** se o GitHub avalia o check-run mais recente de cada nome no commit, que é o que transforma o passo 2 em brecha. Teste: numa PR descartável para a `staging`, deixar a suíte vermelha, comentar sem aprovar e ver se o botão de merge libera.

**Evidência de que não houve escape até agora:** nos merges #7205 a #7212 na `staging`, todos tinham `coverage` e `search_integration` com um check verde (ao lado de versões puladas) e `suite-inteira` verde.

**Correção recomendada (não aplicada):** no ruleset, trocar `coverage` e `search_integration` por `suite-inteira` (status gravado pelo `github.token`, origem GitHub Actions). Considerar também `require_last_push_approval: true` ou `dismiss_stale_reviews_on_push: true`.

## Como aplicar num CI parecido

### Princípios

1. **Separe roteamento de bloqueio.** O job que decide o que rodar não reprova nada por regra de negócio. Quem bloqueia é um status de commit que só fecha verde quando a suíte inteira passou.
2. **Nunca exija no ruleset um check de job condicional.** Pulado conta como verde. Exija um status que nasce `pending` e só um job de fechamento pode marcar `success`.
3. **Falhe fechado.** Erro de API ou git derruba o `plan`, nunca cai no modo mais barato. Arquivo de código sem spec correspondente roda tudo.
4. **O resultado no commit decide, não o histórico de eventos.** Aprovação anterior não prova nada; o que vale é o check-run mais recente, sem os pulados, no SHA do head.
5. **Lista de arquivos globais explícita:** dependências, schema, config, suporte de teste, o próprio CI e o próprio seletor. Mudou um deles, roda tudo.
6. **Teto de tamanho para o modo diff:** se a seleção não cabe num shard, roda a suíte inteira.
7. **Concorrência pensada por evento:** push cancela, aprovação espera, review de comentário e rerun ficam isolados.
8. **Teste o seletor.** É código puro (sem framework), com injeção de `exists`, `timings`, `sources` e `guards` para testar sem disco.

### Checklist de implantação

- [ ] Job `plan` com saídas `full` e `spec_files` (e outras flags de serviços caros, como `search`).
- [ ] Seletor de testes em código puro, com lista de globais, mapeamento por nome, "na dúvida roda tudo" e teto de tamanho, coberto por teste.
- [ ] Gatilho `pull_request_review: submitted` com filtro de aprovação no `if:` do `plan`.
- [ ] Status de commit próprio aberto como `pending` pelo `plan` e fechado por um job `always()` no fim.
- [ ] Ruleset exigindo **só** esse status (mais aprovação), nunca os jobs condicionais.
- [ ] Permissões: `checks: read` (ler check-runs) e `statuses: write` (gravar o status).
- [ ] Concorrência com grupos separados para review que não aprova e para rerun.
- [ ] Teste de fumaça da proteção: suíte vermelha mais comentário não pode liberar o merge.

### Pontos fracos conhecidos do desenho

- **Rerun reaproveita o `plan` da 1ª tentativa:** se ela foi diff, o rerun continua só no diff.
- **O feedback do push é parcial:** quebra fora do mapeamento por nome só aparece na aprovação, mais tarde no ciclo.
- **PR só de docs** fica com o status pendente até a aprovação (esperado, mas pode confundir).
- **Aprovação não acompanha push** com a configuração atual do ruleset; o desenho compensa rodando full em push de PR já aprovada, mas isso não substitui `require_last_push_approval`.

## Relacionados

- [[20-Learnings/_Learnings-MOC]]
- [[30-Pointers/CI do achei-b2b - workflow, seletor de specs e ruleset da staging]]
- [[70-Todos/quality-guard/QGT-005 - Gate do repo cobrir os scripts Python do plugin|QGT-005]]: o gate deste repo (`./scripts/quality.sh` no CI, Ubuntu e Windows) roda tudo a cada push; o desenho acima é referência se um dia ele ficar caro ou precisar de check obrigatório.
- [[60-Achados/quality-guard/QG-001 - diff-coverage do template da falso verde com diff.mnemonicPrefix|QG-001]]: outro caso de gate que fica verde sem ter verificado nada, como o check pulado que conta como sucesso.
