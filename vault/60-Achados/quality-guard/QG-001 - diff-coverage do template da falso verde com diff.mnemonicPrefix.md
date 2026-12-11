---
type: achado
id: QG-001
created: 2026-12-08
updated: 2026-12-10
project: "quality-guard"
module: "templates-js-ts"
severity: P1
category: teste
status: corrigido
verified: orquestrador
base_commit: "a93e9f8"
evidence:
  - "templates/js-ts/scripts/check-diff-coverage.mjs:114"
  - "templates/js-ts/scripts/check-diff-coverage.mjs:161"
  - "tests/check-diff-coverage.test.mjs"
issue: ""
pr: "https://github.com/rennanbastosc-source/quality-guard/pull/6"
tags:
  - achado
  - quality-guard
  - achado/P1
  - modulo/templates-js-ts
---

# QG-001 — diff-coverage do template dá falso verde com `diff.mnemonicPrefix`

## Problema
`templates/js-ts/scripts/check-diff-coverage.mjs` só reconhece arquivos do diff pela linha `+++ b/<arquivo>`. Com `diff.mnemonicPrefix=true` no git config do usuário, o `git diff <merge-base>` contra a árvore de trabalho emite `+++ w/<arquivo>`, o parser descarta todos os arquivos e o check termina sem linha nenhuma a cobrir: passa sem conferir nada.

Regra violada: o README promete "100% PR diff-coverage (lines & branches)" (`README.md:3`), e a quality-guard diz que o gate exige 100% das linhas e branches do diff. Impacto (hipótese, não observada num repo consumidor): quem roda o gate local numa máquina com essa config vê diff-coverage verde num diff sem teste e só descobre no CI, onde o git não tem essa config.

## Como aconteceu
Executado nesta sessão (2026-12-08), na raiz do repo, em `a93e9f8`:

```text
$ node --test tests/check-diff-coverage.test.mjs
ℹ tests 9
ℹ pass 4
ℹ fail 5
$ GIT_CONFIG_GLOBAL=/dev/null node --test tests/check-diff-coverage.test.mjs
ℹ tests 9
ℹ pass 9
ℹ fail 0
```

Os 5 que falham: "catches uncommitted working-tree edits and untracked files before commit", "handles lines starting with ++ and ++ <space> inside hunks without off-by-one", "fails on added line with unexercised BRDA branch (0 or -)", "handles UTF-8 paths with accents via core.quotepath=false", "fails when required dir file is missing from lcov, unless excluded". Num deles a asserção mostra `actual: 0, expected: 1` (exit code 0 quando deveria falhar).

Config global da máquina (`git config --global --get-regexp 'diff\.'`): `diff.algorithm histogram`, `diff.colormoved plain`, `diff.mnemonicprefix true`.

Prefixo emitido, num repo temporário com `f.js` novo:

```text
$ git diff -U0 HEAD | grep '^+++'
+++ w/f.js
$ git diff -U0 --src-prefix=a/ --dst-prefix=b/ HEAD | grep '^+++'
+++ b/f.js
```

## Contexto
O sales-agent copiou este script e já corrigiu na própria cópia (`~/Documents/sales-agent/scripts/check-diff-coverage.mjs:158-180`), em dois commits de lá: `600aef8 fix(scripts): diff-coverage imune a diff.mnemonicPrefix/noprefix do git config` e `7931ab6 fix(scripts): diff-coverage também imune a textconv, diff externo e diff.relative`. A versão corrigida passa `-c diff.relative=false`, `--no-ext-diff`, `--no-textconv`, `--no-color`, `--src-prefix=a/`, `--dst-prefix=b/`. O template ficou para trás: a correção não voltou para cá.

O que a correção precisa preservar: o parser imune a linhas `++` dentro de hunk e caminhos UTF-8 com `core.quotepath=false` (commit `6258fc3`), e o suporte à árvore de trabalho pré-commit (arquivos não rastreados via `ls-files --others`).

## Onde procurar
- `templates/js-ts/scripts/check-diff-coverage.mjs:114` — `row.startsWith('+++ b/')`: onde o arquivo é reconhecido.
- `templates/js-ts/scripts/check-diff-coverage.mjs:158-166` — `collectAddedLines`, que monta o `git diff` sem prefixos explícitos; a correção cai aqui.
- `tests/check-diff-coverage.test.mjs` — suíte que já pega o problema quando a máquina tem a config; falta um teste que force a config.
- `~/Documents/sales-agent/scripts/check-diff-coverage.mjs:158-180` — a correção de referência.

## Como testar
- Reproduzir (**executado**): `node --test tests/check-diff-coverage.test.mjs` numa máquina com `diff.mnemonicprefix=true`.
- Teste que deveria existir (não existe): em `tests/check-diff-coverage.test.mjs`, rodar um caso de diff não coberto com `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=diff.mnemonicPrefix GIT_CONFIG_VALUE_0=true` (e outro com `diff.noprefix=true`) no ambiente do processo filho e afirmar exit code 1. Assim a regressão aparece em qualquer máquina, inclusive no CI.

## Como validar que foi resolvido
- [ ] `node --test` passa 14/14 com a config global desta máquina (sem `GIT_CONFIG_GLOBAL=/dev/null`).
- [ ] Teste novo com `diff.mnemonicPrefix`/`diff.noprefix` forçados falha antes da correção e passa depois.
- [ ] CI do repo (`.github/workflows/ci.yml`, Ubuntu e Windows) verde.
- [ ] Repos que copiaram o script conferidos: sales-agent já corrigido; os demais listados em Lacunas.

## Lacunas
- Quais outros repos copiaram o template e ainda têm a versão vulnerável. Não procurei além do sales-agent. Coletar: `grep -rln "startsWith('+++ b/')" ~/Documents ~/Documents/github --include=check-diff-coverage.mjs` e conferir se cada um tem `--dst-prefix=b/`.
- Se o workflow reutilizável `quality.yml@v1` é afetado: no runner do GitHub não há essa config global, então a hipótese é que não, mas não executei.

## Opções de correção
- A: portar a versão do sales-agent (`600aef8` + `7931ab6`) para o template, com o teste novo. Custo baixo; o template e o sales-agent voltam a ficar iguais.
- B: só `--src-prefix=a/ --dst-prefix=b/`. Menor, mas deixa `textconv`, diff externo e `diff.relative` em aberto, que o sales-agent já precisou fechar.
- C: aceitar qualquer prefixo no parser (`+++ <x>/`). Não cobre `diff.noprefix` (sem prefixo nenhum) e fica mais frágil que fixar a saída.

## Histórico
- 2026-12-08: registrado (Claude Code, na investigação das skills para o plugin quality-guard).
- 2026-12-10: **corrigido** pela PR #6 (https://github.com/rennanbastosc-source/quality-guard/pull/6, `state: MERGED`, merge `4a66c26` na main; commit da correção `75a30eb fix(diff-cover): formato do git diff imune à config do usuário`). Conferido nesta sessão na main em `4a66c26`: `grep -n "src-prefix" templates/js-ts/scripts/check-diff-coverage.mjs` → linha 208 (`'--src-prefix=a/'`, seguida de `'--dst-prefix=b/'`, `--no-ext-diff`, `--no-textconv`, `--no-color`, `--no-relative`); `tests/check-diff-coverage.test.mjs:90-91` força `diff.mnemonicPrefix` e `diff.noprefix`; `node --test` com a config global desta máquina (`diff.mnemonicprefix true`) → `tests 20, pass 20, fail 0` (critérios 1 e 2 de "Como validar"; o 14/14 do critério virou 20/20 com os testes novos). Não conferidos aqui: o CI da PR (critério 3) e os outros repos que copiaram o script (critério 4, ver Lacunas). **Drift do README:** a seção "Limitação conhecida" (`README.md:145-147` na main `4a66c26`) ainda descreve o problema como aberto ("ainda não entrou no template") e `README.md:85` remete a ela; corrigir numa PR futura.
