---
type: pointer
created: 2026-12-10
updated: 2026-12-10
status: active
project: "achei-b2b"
source: "https://github.com/oitedi/achei-b2b/blob/staging/.github/workflows/ci.yml"
tags:
  - pointer
  - ci
  - github-actions
---

# CI do achei-b2b: workflow, seletor de specs e ruleset da staging

Onde ler, no repo privado `oitedi/achei-b2b`, o CI estudado em [[20-Learnings/2026-12-10 - ci - CI seletivo roda a suíte inteira só na aprovação e o ruleset precisa exigir um status próprio|CI seletivo]]. Conferido em 2026-12-10, com `ci.yml` igual na `staging` e na `main` (blob `d473eb38`).

| O quê | Onde |
|---|---|
| Workflow principal: `plan`, `test`, `coverage`, `search_integration`, `suite_status`, scans | `.github/workflows/ci.yml` (job `plan` por volta da linha 81) |
| Seletor de specs do modo diff | `lib/scripts/ci_spec_selection.rb` |
| Tempos por spec usados no teto de tamanho | `spec/ci_timings.json` |
| Rerun dos shards perdidos em spot | `.github/workflows/ci-spot-rerun.yml` |
| Alerta de merge com CI vermelho (mesma regra dos check-runs) | `.github/workflows/red-ci-merge-alert.yml` |
| Commit que criou o status `suite-inteira` | `e9fb6cb9` (2026-12-07) |
| Ruleset "staging: aprovação + suíte verde" | id `28952229`, `gh api repos/oitedi/achei-b2b/rulesets/28952229` |

Leitura pela API, sem clonar:

```bash
gh api -H 'Accept: application/vnd.github.raw' repos/oitedi/achei-b2b/contents/.github/workflows/ci.yml
gh api repos/oitedi/achei-b2b/rules/branches/staging
gh variable list -R oitedi/achei-b2b   # CI_RUNNER_LABEL, CI_SHARDS_*, CI_USE_MATRIX
```

## Relacionados

- [[30-Pointers/_Pointers-MOC]]
