# Quality Guard

> **EN:** A minimal, zero-bloat quality template for coding agents and CI. Replaces heavy local gate plugins with native linters (`complexity <= 15` + AST DB-mock blocking), 100% PR diff-coverage (lines & branches), a 10-line `pre-push` hook blocking direct pushes to `main`/`master`, and a 45-line agent skill.

Template enxuto e multi-stack para garantir qualidade real em projetos com agentes de código (Antigravity, Claude Code, Codex) **sem plugin pesado, sem recibos locais e sem duplicar o CI**.

## Princípio

- **O GitHub Actions é o portão oficial de merge** (ambiente real Linux, `--frozen-lockfile`, Docker, cobertura global + diff-cover).
- **Complexidade ciclomática ≤ 15 fica no linter nativo** (AST real: ESLint, Ruff, golangci-lint, RuboCop) — nunca em ferramenta externa nem apenas como pedido em prompt.
- **Legado usa ratchet por arquivo** (teto numérico por arquivo no linter), nunca `eslint-disable` infinito.
- **Hook `pre-push` de 10 linhas** (0 ms em branches de PR): apenas bloqueia `git push` direto em `main`/`master` (essencial em repos privados do GitHub Free sem Branch Protection).
- **Skill enxuta ([`SKILL.md`](SKILL.md))** (~45 linhas): orienta testes unitários e de integração com banco real, quebra coesa de funções e execução única do comando de qualidade antes do commit/PR.

## Estrutura do template

```text
SKILL.md                                      Skill global reutilizável (~/.agents/skills/quality-guard)
templates/
  hooks/pre-push                              Hook minimalista (bloqueia push direto em main/master)
  js-ts/
    eslint.quality-rules.mjs                  ESLint 9 flat config: CC <= 15, ratchet de legado e AST anti-mock-DB
    scripts/check-diff-coverage.mjs           Diff-coverage 100% (linhas + branches) em Node zero-dep
    ci-workflow-snippet.yml                   Job pronto para .github/workflows/ci.yml
  python/
    pyproject.quality.toml                    Ruff (C901 <= 15) + pytest-cov
    ci-workflow-snippet.yml                   Job CI com Ruff + pytest + diff-cover
  go/golangci.yml                             gocyclo/cyclop <= 15
  ruby/rubocop.yml                            Metrics/CyclomaticComplexity <= 15
tests/                                        Testes automatizados do check-diff-coverage e do hook pre-push
```

## Instalação da skill global (uma vez por máquina)

Clone diretamente em `~/.agents/skills/quality-guard` (lido por Antigravity, Claude Code e Codex):

```sh
git clone https://github.com/rennanbastosc-source/quality-guard ~/.agents/skills/quality-guard
```

## Adoção rápida por stack

### 1. Hook `pre-push` (qualquer stack)

```sh
mkdir -p .githooks
cp ~/.agents/skills/quality-guard/templates/hooks/pre-push .githooks/pre-push
chmod +x .githooks/pre-push
git config core.hooksPath .githooks
```

No Windows, garanta o bit executável no índice do Git:

```sh
git update-index --chmod=+x .githooks/pre-push
```

### 2. JS / TS (ESLint 9 + Vitest + GitHub Actions)

1. Copie `templates/js-ts/scripts/check-diff-coverage.mjs` para `scripts/check-diff-coverage.mjs`.
2. Adapte `templates/js-ts/eslint.quality-rules.mjs` no seu `eslint.config.mjs`:
   - **Projeto novo:** ligue `complexity: ['error', { max: 15 }]` sem overrides.
   - **Projeto existente:** liste os arquivos acima de CC 15 em `legacyMaxByFile` com o teto atual de cada um (ratchet — se subir 1 ponto quebra o CI; ao refatorar, só baixa).
3. Garanta `'lcov'` nos reporters de cobertura do `vitest.config.ts` e adicione o step do `templates/js-ts/ci-workflow-snippet.yml` no `.github/workflows/ci.yml` com `fetch-depth: 0` no `actions/checkout@v4`.

### 3. Python (Ruff + pytest + diff-cover)

Copie as seções de `templates/python/pyproject.quality.toml` para o `pyproject.toml` e adicione `templates/python/ci-workflow-snippet.yml` no CI.

### 4. Go / Ruby

Use `templates/go/golangci.yml` ou `templates/ruby/rubocop.yml` junto com o coverage nativo no CI.

### 5. Workflow reutilizável (JS/TS)

Em vez de copiar jobs, chame o workflow versionado. Ele faz checkout do merge do PR com a base (`fetch-depth: 0`), instala com lockfile congelado e roda o comando único de qualidade do repo:

```yaml
jobs:
  quality:
    uses: rennanbastosc-source/quality-guard/.github/workflows/quality.yml@v1
    with:
      package-manager: pnpm        # pnpm | npm | bun
      quality-command: pnpm quality
      coverage-artifact: coverage/ # opcional
      env: |                       # opcional, só valores não secretos
        TZ=America/Sao_Paulo
```

O check aparece como `<job do caller> / Quality` (no exemplo, `quality / Quality`); use esse nome nos required checks do ruleset.

## Testes do próprio template

```sh
node --test
```

## Licença

[MIT](LICENSE)
