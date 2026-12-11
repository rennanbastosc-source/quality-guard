---
type: project
created: 2026-12-11
updated: 2026-12-11
status: active
project: "quality-guard"
module: "gate-ci"
verified_against: "256ad24"
covers:
  - "scripts/quality.sh"
  - ".github/workflows/ci.yml"
  - "pyproject.toml"
  - "requirements-dev.txt"
  - "tests/python/conftest.py"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/gate-ci
---

# Gate e CI do repo

## Objetivo
O portão de qualidade do **próprio** quality-guard (não o dos projetos atendidos, que fica nos templates): um comando só, `./scripts/quality.sh`, igual na máquina local e no CI, cobrindo os testes Node dos templates, o ruff e o pytest dos scripts Python do plugin.

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `scripts/quality.sh` | `node --test` (templates e `pre-push`), `ruff check .` e `pytest`; o Python roda por `uv run --python 3.12 --no-project --with-requirements requirements-dev.txt` |
| `requirements-dev.txt` | versões fixas: `pytest`, `pytest-cov`, `ruff` |
| `pyproject.toml` | ruff (`C90` com `max-complexity = 15`, ratchet; `E501` ignorado) e pytest com `--cov=skills --cov-branch --cov-fail-under=100` |
| `.github/workflows/ci.yml` | job `Tests` em `ubuntu-latest` e `windows-latest`, com Node 22 e `uv`, roda `./scripts/quality.sh` |
| `tests/python/conftest.py` | carrega cada script pelo caminho (`SCRIPTS`: `commit_reminder`, `pr_facts`, `kody_progress`), um módulo novo por teste, e lê as fixtures gravadas |

## Fluxos
Commit com código → lembrete do [[Hook de commit]] → `./scripts/quality.sh` local → push → `ci.yml` roda o mesmo script nos dois sistemas.

## Invariantes e cuidados
- 100% de linhas e branches em `skills/`: os scripts rodam em toda sessão de todo projeto. Trecho que só roda em processo filho entra no teste por `runpy`, não por exclusão (`pyproject.toml`).
- Os scripts não são pacote: rodam soltos, chamados pelo hook e pelas skills; o `conftest.py` os carrega como o Claude Code faz.
- O CI roda também no Windows: saída com emoji precisa de `sys.stdout.reconfigure(encoding="utf-8")` (feito nos três scripts).
- `max-complexity = 15` é ratchet: não suba.
- Precisa de `node` e `uv` na máquina; não há `pytest` no Python do sistema.

## Relacionados
- [[Hook de commit]] · [[Skill merge-pr]] · [[Monitor do Kody]] · [[Templates JS-TS]] · [[Templates Python Go Ruby Kody e pre-push]] · [[Plugin e instalacao]]
