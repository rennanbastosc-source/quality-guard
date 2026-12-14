---
type: project
created: 2026-12-11
updated: 2026-12-13
status: active
project: "quality-guard"
module: "templates-outros"
verified_against: "aa16785"
covers:
  - "templates/python/**"
  - "templates/go/**"
  - "templates/ruby/**"
  - "templates/kody/**"
  - "kodus-config.yml"
  - "templates/hooks/**"
  - "tests/pre-push.test.mjs"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/templates-outros
---

# Templates Python, Go, Ruby, Kody e pre-push

## Objetivo
Os modelos de configuração que os projetos das outras stacks copiam para ter complexidade ≤ 15 e cobertura no CI, mais dois modelos transversais: o `kodus-config.yml` que ativa o review automático do Kody em toda PR a cada push e o hook `pre-push` que bloqueia push direto na branch principal.

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `templates/python/pyproject.quality.toml` | ruff com `C901` e `max-complexity = 15`; pytest com cobertura de branches e `--cov-fail-under=95` |
| `templates/python/ci-workflow-snippet.yml` | modelo de `ci.yml` Python (Ruff, pytest, diff-cover) |
| `templates/go/golangci.yml` | `golangci-lint` v2 com `gocyclo` e `cyclop` |
| `templates/ruby/rubocop.yml` | `Metrics/CyclomaticComplexity` máx. 15 |
| `templates/kody/kodus-config.yml` | Fonte única da configuração igual nos quatro repos: `automatedReviewActive: true`, `reviewCadence: automatic`, `summary.generatePRSummary: false`; o `kodus-config.yml` da raiz prevalece sobre o painel quando "Prefer kodus-config.yml settings" está ligado e é lido da raiz da `main` |
| `kodus-config.yml` | cópia byte a byte do template na raiz deste repo, como em todos os outros |
| `templates/kody/rules-backups/` | snapshots limpos das Kody Rules (`AAAA-MM-DD-N-<rótulo>.json`, formato `{snapshot, taken_at, rules}`): rules globais com título, status, severidade, escopo, path e texto; rules de repo só com título, status e severidade. Sem UUIDs, teamId, IDs de repo nem exemplos (o repo é público). O `README.md` da pasta traz a restauração por `kodus rules create --repo-id global` e o teste de restauração de 2026-12-11 |
| `templates/hooks/pre-push` | recusa push para `refs/heads/main` ou `master` (instalação: `git config core.hooksPath .githooks`; escape: `--no-verify`) |
| `tests/pre-push.test.mjs` | testes do hook `pre-push` |

## Fluxos
Projeto novo copia o modelo da sua stack para a raiz (`pyproject.toml`, `.golangci.yml`, `.rubocop.yml`), o `pre-push` para `.githooks/` e o `kodus-config.yml` para a raiz. O README descreve a adoção por stack.

## Invariantes e cuidados
- O Kody é BYOK, pago por chamada. O dono aceitou uma revisão automática a cada push; cada push de correção também inicia outra revisão. A [[Skill merge-pr]] espera o check no head e usa `@kody start-review` só como fallback quando a automação não inicia ou é pulada.
- Plano free do Kody: 10 rules ativas. O Kody deduz o filtro de extensões de uma rule pelos exemplos e pelo texto, e o `kodus rules update` mantém os exemplos antigos: mudar o alcance é recriar a rule, com a frase de "language-agnostic" no texto (learning do trail "O Kody deduz o filtro de…"). Mude rules só com o check "Kody Code Review" concluído em todas as PRs abertas.
- O `pre-push` lê os refs do stdin e ignora o push de remoção (sha zero).
- A régua de complexidade (15) é a mesma em todas as stacks e na [[Skill quality-guard]].

## Relacionados
- [[Templates JS-TS]] · [[Skill merge-pr]] · [[Gate e CI do repo]]
