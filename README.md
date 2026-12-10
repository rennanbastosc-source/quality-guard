# Quality Guard

> **EN:** A minimal, zero-bloat quality template for coding agents and CI. Replaces heavy local gate plugins with native linters (`complexity <= 15` + AST DB-mock blocking), 100% PR diff-coverage (lines & branches), a 14-line `pre-push` hook blocking direct pushes to `main`/`master`, a reusable GitHub Actions workflow, and a ~70-line agent skill.

Template enxuto e multi-stack para garantir qualidade real em projetos com agentes de código (Antigravity, Claude Code, Codex) **sem plugin pesado, sem recibos locais e sem duplicar o CI**.

## Princípio

- **O GitHub Actions é o portão oficial de merge** (ambiente real Linux, `--frozen-lockfile`, Docker, cobertura global + diff-cover).
- **Complexidade ciclomática ≤ 15 fica no linter nativo** (AST real: ESLint, Ruff, golangci-lint, RuboCop) — nunca em ferramenta externa nem apenas como pedido em prompt.
- **Legado usa ratchet por arquivo** (teto numérico por arquivo no linter), nunca `eslint-disable` infinito.
- **Hook `pre-push` de 14 linhas** (0 ms em branches de PR): apenas bloqueia `git push` direto em `main`/`master` (essencial em repos privados do GitHub Free sem Branch Protection).
- **Skill enxuta ([`SKILL.md`](SKILL.md))** (~70 linhas): orienta testes unitários e de integração com banco real, quebra coesa de funções e execução única do comando de qualidade antes do commit/PR.

## Estrutura do repositório

```text
SKILL.md                                      Skill genérica reutilizável (Antigravity, Claude Code, Codex)
.github/workflows/
  ci.yml                                      CI do próprio repo: node --test em Ubuntu e Windows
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
  kody/kodus-config.yml                       Kody (Kodus) só pré-merge e só em comentários
tests/                                        Testes do check-diff-coverage, das regras ESLint e do hook pre-push
.obsidian-vault.toml                          Liga o repo ao vault do Second Brain (plugin obsidian-full-sb)
vault/                                        Second Brain do repo: achados, to-dos e histórico de merges
```

## Instalação (uma vez por máquina)

Clone o repositório e guarde o caminho em `QG`; os comandos de adoção abaixo copiam os templates de lá:

```sh
git clone https://github.com/rennanbastosc-source/quality-guard ~/Documents/github/quality-guard
QG=~/Documents/github/quality-guard
```

Para usar a skill genérica, copie `SKILL.md` para a pasta de skills que o seu agente lê (Antigravity, Claude Code e Codex leem `~/.agents/skills`).

Antes, confira o destino: se `~/.agents/skills/quality-guard/SKILL.md` já existir (uma cópia adaptada a um projeto, um clone antigo deste repo ou um link), não sobrescreva sem saber o que é. As duas skills têm o mesmo nome e o agente carrega uma só. O bloco abaixo define o próprio `QG` (ajuste o caminho), não apaga nada e só copia quando o clone existe e o destino está livre. Funciona em Linux, macOS e no Git Bash do Windows:

```sh
QG=~/Documents/github/quality-guard   # ajuste para o caminho do seu clone
D=~/.agents/skills/quality-guard
if [ ! -f "$QG/SKILL.md" ]; then
  echo "Não achei $QG/SKILL.md: ajuste QG para o caminho do clone."
elif [ -e "$D/SKILL.md" ] || [ -L "$D/SKILL.md" ]; then
  echo "Já existe $D/SKILL.md: confira o que é antes de substituir."
else
  mkdir -p "$D" && cp "$QG/SKILL.md" "$D/SKILL.md"
fi
```

A cópia não acompanha o clone. Para atualizar depois de um `git pull` em `$QG`, e só se a cópia em `$D` for desta instalação: renomeie-a com `mv ~/.agents/skills/quality-guard/SKILL.md ~/.agents/skills/quality-guard/SKILL.md.bak`, rode o bloco acima de novo e, depois de conferir que `SKILL.md` voltou, apague o `.bak`. Se o bloco recusar, a versão anterior continua no `.bak`.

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

1. Copie `$QG/templates/js-ts/scripts/check-diff-coverage.mjs` para `scripts/check-diff-coverage.mjs` (veja a limitação conhecida abaixo).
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

### 6. Review do Kody (Kodus) só pré-merge

O Kody é BYOK (cada revisão é uma chamada paga ao LLM e leva de 5 a 30 min), então ele não revisa a cada push nem no pre-push: a revisão acontece uma vez, na nuvem e dentro da PR, quando ela vai ser mergeada.

```sh
cp "$QG/templates/kody/kodus-config.yml" kodus-config.yml
```

1. Ligue **Prefer kodus-config.yml settings** no repositório (sem isso o arquivo é ignorado em silêncio e o Kody revisa, e cobra, a cada push). Pelo painel ou pela CLI (`npm i -g @kodus/cli`, `kodus auth login`):
   ```sh
   kodus config remote set <owner>/<repo> kodusConfigFileOverridesWebPreferences true
   kodus config remote show <owner>/<repo>   # automatedReviewActive = false  from kodus-config.yml
   ```
   O arquivo é lido da raiz da `main`, então só vale depois de mergeado. Repositório renomeado continua no Kodus com o nome antigo (`kodus config remote list`).
2. Peça a revisão com `@kody start-review` na PR, depois do CI verde (a skill `merge-pr` faz isso). Os pedidos seguintes revisam só os commits novos.
3. O Kody escreve **só em comentários**: `summary.generatePRSummary: false` impede que ele reescreva a descrição da PR com o resumo dele (o padrão `replace` apaga o texto do autor).
4. Não instale o `kodus hook install`: ele grava em `.git/hooks/pre-push` e ignora `core.hooksPath`, então nem rodaria num repo com o hook deste template, e revisaria a cada push.

Para conferir: cada push passa a gerar uma execução `skipped` com "Automated Review is disabled" no histórico (`kodus pr reviews <N> --repo-id <id do repo no GitHub>`).

## Testes do próprio template

```sh
node --test
```

O CI (`.github/workflows/ci.yml`) roda a mesma suíte em Ubuntu e Windows. Localmente, se o seu git config global tem `diff.mnemonicPrefix` ou `diff.noprefix`, cinco testes do diff-coverage falham pela limitação abaixo; para conferir o resto da suíte enquanto ela não for corrigida, rode `GIT_CONFIG_GLOBAL=/dev/null node --test`.

## Limitação conhecida

- **Diff-coverage com prefixos do git do usuário.** `templates/js-ts/scripts/check-diff-coverage.mjs` reconhece os arquivos do diff só pela linha `+++ b/<arquivo>`. Com `diff.mnemonicPrefix=true` (ou `diff.noprefix=true`) no git config, o `git diff` contra a árvore de trabalho emite `+++ w/<arquivo>` (ou sem prefixo), nenhum arquivo é reconhecido e o check passa sem conferir nada. No CI isso não acontece, porque o runner não tem essas configs. A correção (prefixos explícitos `--src-prefix=a/ --dst-prefix=b/` no `git diff`) está registrada no achado QG-001 do vault e ainda não entrou no template; repos que já copiaram o script devem aplicá-la na própria cópia.

## Second Brain do repo

Achados de auditoria, to-dos e o histórico de merges deste repo ficam no vault Obsidian em `vault/`, declarado no `.obsidian-vault.toml` (vault `second_brain_quality_guard`, achados com prefixo `QG-`). As notas são gravadas pelo MCP `vault` do plugin obsidian-full-sb (repositório privado do mantenedor), que valida cada gravação; não edite as notas direto no disco. Quem não usa esse plugin pode ignorar `vault/` e o `.obsidian-vault.toml`: nada do template depende deles. Numa máquina nova com o plugin, o preflight (skill `obsidian-full-sb:vault-setup`) confere a liberação em `trusted_vaults`, o registro do vault no Obsidian e o plugin MCP Server, cujo código e porta não são versionados.

## Próximos passos

O repositório vai virar um plugin do Claude Code com três skills: `quality-guard` (a versão usada nos projetos, com o hook de commit), `create-pr` e `merge-pr`. O plano e o andamento estão nos to-dos `QGT-003` a `QGT-005` do vault. Até lá, `SKILL.md` na raiz continua sendo a skill genérica descrita acima.

## Licença

[MIT](LICENSE)
