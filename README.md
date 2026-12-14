# Quality Guard

> **EN:** A minimal, zero-bloat quality template for coding agents and CI. Replaces heavy local gate plugins with native linters (`complexity <= 15` + AST DB-mock blocking), 100% PR diff-coverage (lines & branches), a 14-line `pre-push` hook blocking direct pushes to `main`/`master`, a reusable GitHub Actions workflow, and a Claude Code plugin with three skills (`quality-guard`, `create-pr`, `merge-pr`) plus a pre-commit reminder hook.

Template enxuto e multi-stack para garantir qualidade real em projetos com agentes de código (Antigravity, Claude Code, Codex) **sem plugin pesado, sem recibos locais e sem duplicar o CI**.

## Princípio

- **O GitHub Actions é o portão oficial de merge** (ambiente real Linux, `--frozen-lockfile`, Docker, cobertura global + diff-cover).
- **Complexidade ciclomática ≤ 15 fica no linter nativo** (AST real: ESLint, Ruff, golangci-lint, RuboCop) — nunca em ferramenta externa nem apenas como pedido em prompt.
- **Legado usa ratchet por arquivo** (teto numérico por arquivo no linter), nunca `eslint-disable` infinito.
- **Hook `pre-push` de 14 linhas** (0 ms em branches de PR): apenas bloqueia `git push` direto em `main`/`master` (essencial em repos privados do GitHub Free sem Branch Protection).
- **Plugin do Claude Code com três skills** em [`skills/`](skills): `quality-guard` (testes unitários e de integração com banco real, complexidade e execução única do comando de qualidade antes do commit), `create-pr` (abre a PR com as checagens do repo) e `merge-pr` (conferências e revisão do Kody antes do merge), mais o hook que lembra a `quality-guard` antes de um `git commit` com código.

## Estrutura do repositório

```text
.claude-plugin/
  plugin.json                                 Manifesto do plugin quality-guard
  marketplace.json                            Marketplace local (quality-guard-local) para instalar do clone
skills/
  quality-guard/                              Checklist de testes e complexidade; scripts/commit_reminder.py é o hook
  create-pr/                                  Abre ou atualiza a PR com as checagens do repo
  merge-pr/                                   Pipeline de merge; scripts/pr_facts.py e kody_progress.py
hooks/hooks.json                              Registra o lembrete da quality-guard (PreToolUse, Bash)
.github/workflows/
  ci.yml                                      CI do próprio repo: scripts/quality.sh em Ubuntu e Windows
  quality.yml                                 Workflow reutilizável (workflow_call), consumido como @v1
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
  kody/kodus-config.yml                       Kody (Kodus) automático a cada push; só comentários
kodus-config.yml                              Cópia do template para configurar o Kodus neste repo
tests/                                        Testes do check-diff-coverage, das regras ESLint e do hook pre-push
tests/python/                                 Testes dos scripts Python do plugin, com respostas gravadas do gh e do kodus
scripts/install-antigravity.sh                Liga as skills do plugin ao Antigravity (links para este clone)
scripts/quality.sh                            Gate do repo: node --test + ruff (CC <= 15) + pytest (100% linhas e branches)
pyproject.toml, requirements-dev.txt          Config do ruff e do pytest e versões fixas deles
.obsidian-vault.toml                          Liga o repo ao vault do Second Brain (plugin obsidian-full-sb)
vault/                                        Second Brain do repo: achados, to-dos e histórico de merges
```

## Instalação (uma vez por máquina)

Clone o repositório e guarde o caminho em `QG`; os comandos de adoção abaixo copiam os templates de lá:

```sh
git clone https://github.com/rennanbastosc-source/quality-guard ~/Documents/github/quality-guard
QG=~/Documents/github/quality-guard
```

No Claude Code, instale o plugin pelo marketplace local do clone:

```sh
claude plugin marketplace add "$QG"
claude plugin install quality-guard@quality-guard-local
```

As skills aparecem como `quality-guard:quality-guard`, `quality-guard:create-pr` e `quality-guard:merge-pr`, e o hook de commit passa a valer sem mexer no `~/.claude/settings.json`. Se você já registrava o `commit_reminder.py` no `settings.json` ou tinha cópias das skills em `~/.agents/skills`, remova-as depois de instalar o plugin: com as duas ativas, o lembrete e as skills aparecem em dobro.

Dependências: `gh` autenticado (create-pr e merge-pr), a CLI `kodus` para acompanhar a revisão do Kody na statusline (opcional; sem ela a merge-pr segue sem o monitor) e o plugin obsidian-full-sb para a conferência de drift do vault (opcional; sem ele a skill avisa que a conferência não rodou).

No Antigravity, ligue as três skills ao clone:

```sh
"$QG/scripts/install-antigravity.sh"            # cria ou corrige os links em ~/.gemini/config/skills
"$QG/scripts/install-antigravity.sh" --check    # confere sem mexer (sai 1 se faltar algum)
```

Os links apontam para `$QG/skills/<skill>`, então um `git pull` no clone atualiza o Antigravity junto, sem reinstalar. O script corrige link quebrado ou apontando para outro lugar, e nunca sobrescreve uma pasta de verdade com o nome da skill: ele avisa, e a cópia manual sai por decisão sua. `--uninstall` remove só os links deste clone. Só as skills vão para o Antigravity: o hook de commit é do Claude Code, e lá valem o `AGENTS.md` do projeto e o CI. O `agy plugin install` também importa plugins do Claude Code, mas copia o plugin para `~/.gemini/config/plugins`, e cada atualização exigiria reinstalar.

O Codex ainda não tem instalação documentada (to-do `QGT-007`).

## Adoção rápida por stack

### 1. Hook `pre-push` (qualquer stack)

```sh
mkdir -p .githooks
cp "$QG/templates/hooks/pre-push" .githooks/pre-push
chmod +x .githooks/pre-push
git config core.hooksPath .githooks
```

No Windows, garanta o bit executável no índice do Git:

```sh
git update-index --chmod=+x .githooks/pre-push
```

### 2. JS / TS (ESLint 9 + Vitest + GitHub Actions)

1. Copie `$QG/templates/js-ts/scripts/check-diff-coverage.mjs` para `scripts/check-diff-coverage.mjs`.
2. Adapte `$QG/templates/js-ts/eslint.quality-rules.mjs` no seu `eslint.config.mjs`:
   - **Projeto novo:** ligue `complexity: ['error', { max: 15 }]` sem overrides.
   - **Projeto existente:** liste os arquivos acima de CC 15 em `legacyMaxByFile` com o teto atual de cada um (ratchet — se subir 1 ponto quebra o CI; ao refatorar, só baixa).
3. Garanta `'lcov'` nos reporters de cobertura do `vitest.config.ts` e adicione o step do `$QG/templates/js-ts/ci-workflow-snippet.yml` no `.github/workflows/ci.yml` com `fetch-depth: 0` no `actions/checkout@v4`.

### 3. Python (Ruff + pytest + diff-cover)

Copie as seções de `$QG/templates/python/pyproject.quality.toml` para o `pyproject.toml` e adicione `$QG/templates/python/ci-workflow-snippet.yml` no CI.

### 4. Go / Ruby

Use `$QG/templates/go/golangci.yml` ou `$QG/templates/ruby/rubocop.yml` junto com o coverage nativo no CI.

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

### 6. Revisão automática do Kody (Kodus)

O Kody revisa automaticamente toda PR a cada push, inclusive os pushes com correções de threads. Cada revisão é uma chamada BYOK paga ao LLM; o dono aceitou esse custo para ter revisão automática. O check aparece na PR como **Kody Code Review**. `@kody start-review` continua disponível para pedir uma revisão quando a automática não começar (por exemplo, numa PR aberta antes da configuração) ou quando o check for pulado.

```sh
cp "$QG/templates/kody/kodus-config.yml" kodus-config.yml
```

1. O `kodus-config.yml` da raiz deste repo é uma cópia byte a byte do template acima. Nos outros repos, copie o template para a raiz. O arquivo só prevalece sobre as preferências do painel quando **Prefer kodus-config.yml settings** está ligado no Kodus. Configure isso pelo painel ou pela CLI (`npm i -g @kodus/cli`, `kodus auth login`):
   ```sh
   kodus config remote set <owner>/<repo> kodusConfigFileOverridesWebPreferences true
   kodus config remote show <owner>/<repo>   # automatedReviewActive = true  from kodus-config.yml
   ```
   O arquivo é lido da raiz da `main`, então a configuração do repo vale depois de mergeada. Repositório renomeado continua no Kodus com o nome antigo (`kodus config remote list`).
2. Depois de cada push, espere o check **Kody Code Review** no head da PR. A skill `merge-pr` acompanha a revisão automática com `kody_progress.py`; ela só comenta `@kody start-review` se a revisão automática não iniciar ou o check for pulado. Depois de uma correção, a revisão automática cobre os commits novos.
3. O Kody escreve **só em comentários**: `summary.generatePRSummary: false` impede que ele reescreva a descrição da PR com o resumo dele (o padrão `replace` apaga o texto do autor).
4. Não instale o `kodus hook install`: ele grava em `.git/hooks/pre-push` e ignora `core.hooksPath`, então não funciona com o hook deste template. A revisão automática acontece na PR pelo Kodus.

As Kody Rules (o plano free aceita 10 ativas) e os snapshots delas ficam em [`templates/kody/rules-backups/`](templates/kody/rules-backups/README.md).

Para conferir: depois do push, procure o check **Kody Code Review** no head da PR (`gh pr checks <N>`) ou a execução no histórico (`kodus pr reviews <N> --repo-id <id do repo no GitHub>`). Se o check não começar ou ficar `skipped`, peça uma revisão com `@kody start-review`.

## Testes do próprio template

```sh
./scripts/quality.sh
```

Um comando só, o mesmo no CI (`.github/workflows/ci.yml`, Ubuntu e Windows) e na máquina: `node --test` (diff-coverage, regras ESLint e hook `pre-push`), `ruff` com complexidade ≤ 15 e `pytest` nos scripts Python do plugin, com 100% de linhas e branches. Precisa de `node` e do [`uv`](https://docs.astral.sh/uv/), que baixa o Python 3.12, o ruff e o pytest nas versões de `requirements-dev.txt`.

Os testes de `pr_facts.py` e `kody_progress.py` não chamam a rede: usam respostas reais do `gh` e do `kodus` gravadas da PR #7 (`tests/python/fixtures/`). Os testes do hook `commit_reminder.py` usam repositórios git temporários, com e sem configs do usuário que mudam a saída do git (`diff.mnemonicPrefix`, `diff.noprefix`, cor forçada, `core.quotepath`).

## Second Brain do repo

Achados de auditoria, to-dos e o histórico de merges deste repo ficam em `vault/`, declarado no `.obsidian-vault.toml` (vault `second_brain_quality_guard`, achados com prefixo `QG-`). O MCP local `vault`, servido por `bin/vault-router`, lê e grava diretamente nessa pasta e valida cada gravação; use-o para editar as notas. O leitor humano é `bin/vault-viewer`. Quem não usa o plugin `obsidian-full-sb` pode ignorar `vault/` e o `.obsidian-vault.toml`: nada do template depende deles.

## Próximos passos

O to-do `QGT-007` (instalar as skills do plugin para o Codex) está no vault.

## Licença

[MIT](LICENSE)
