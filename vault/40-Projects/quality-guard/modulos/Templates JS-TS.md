---
type: project
created: 2026-12-11
updated: 2026-12-11
status: active
project: "quality-guard"
module: "templates-js-ts"
verified_against: "256ad24"
covers:
  - "templates/js-ts/**"
  - ".github/workflows/quality.yml"
  - "tests/check-diff-coverage.test.mjs"
  - "tests/eslint-rules.test.mjs"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/templates-js-ts
---

# Templates JS-TS

## Objetivo
O que os projetos JS/TS copiam (ou chamam) para ter no CI as regras que a [[Skill quality-guard]] pede: complexidade ≤ 15 com ratchet por arquivo legado, bloqueio de mock de banco e 100% de cobertura das linhas e branches alteradas. O sales-agent usa o workflow reutilizável `quality.yml@v1` deste repo.

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `templates/js-ts/eslint.quality-rules.mjs:22` | `qualityRules({ sourceFiles, testFiles, maxComplexity = 15, legacyMaxByFile })`: `complexity` ≤ 15, teto próprio por arquivo legado (`:39`) e `no-restricted-syntax` contra `vi.mock`/`jest.mock` de módulos de banco (`:49`) |
| `templates/js-ts/eslint.quality-rules.mjs:19` | `DEFAULT_DB_MOCK_RX`: `db`, `prisma`, `database`, `drizzle` |
| `templates/js-ts/scripts/check-diff-coverage.mjs:1` | gate de diff coverage: lê `coverage/lcov.info` e compara com `git diff -U0 -M <merge-base>` mais arquivos novos não rastreados; `--require-dirs` e `--exclude` |
| `check-diff-coverage.mjs:204` | o `git diff` com `--no-color --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/`: imune à config do git do usuário |
| `check-diff-coverage.mjs:319` | sucesso: "Diff coverage OK (100% …)"; falhas saem 1 |
| `templates/js-ts/ci-workflow-snippet.yml` | modelo de `.github/workflows/ci.yml` (pnpm, Vitest, ESLint) |
| `.github/workflows/quality.yml` | workflow reutilizável (`workflow_call`): inputs de gerenciador de pacotes, versão do Node, `quality-command` e env extra; checkout com `fetch-depth: 0` para o diff coverage; publica o `coverage` como artefato |
| `tests/check-diff-coverage.test.mjs` | testes do gate, inclusive com `diff.mnemonicPrefix`, `diff.noprefix`, cor e diff externo ligados |
| `tests/eslint-rules.test.mjs` | testes das regras ESLint |

## Fluxos
Projeto chama `quality.yml@v1` com `quality-command: pnpm quality` → instala dependências → roda o comando (typecheck, lint com as `qualityRules`, testes com cobertura, `check-diff-coverage.mjs`) → artefato de cobertura.

## Invariantes e cuidados
- O `git diff` do gate passa prefixos e formato explícitos: sem isso, `diff.mnemonicPrefix=true` fazia o gate não achar arquivo nenhum e aprovar sem conferir ([[60-Achados/quality-guard/QG-001 - diff-coverage do template da falso verde com diff.mnemonicPrefix\|QG-001]], corrigido). Learning do trail "O gate de diff coverage força o formato do git diff…".
- Os projetos referenciam `quality.yml@v1`: mudança incompatível no workflow pede tag nova, não mexer na `v1`.
- `legacyMaxByFile` é ratchet: só desce.

## Relacionados
- [[Templates Python Go Ruby Kody e pre-push]] · [[Gate e CI do repo]] (roda os testes deste módulo) · [[Skill quality-guard]]
