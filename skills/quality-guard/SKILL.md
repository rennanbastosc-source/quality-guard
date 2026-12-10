---
name: quality-guard
description: >-
  Checklist de testes, complexidade (CC ≤ 15) e verificação final antes de commitar código no
  sales-agent (ChatBotRDO) e no agentshop-cowork-discord (bot do Discord em Python): casos de
  borda e fluxos de exceção com banco real, asserções fortes, diff coverage 100% (sales-agent),
  ratchet de complexidade e o entrypoint único do repo (`pnpm quality` ou `./scripts/quality.sh`). Use sempre que aparecer a mensagem "🧪 quality-guard" (o hook de commit),
  antes de pedir commit/push ou abrir PR com mudança de código, ao escrever ou revisar testes,
  e quando o usuário perguntar "tá testado?", "cobre os casos de borda?", "roda o quality".
  Não dispare para tarefa só de leitura nem para diff só de notas do vault ou markdown.
---

# quality-guard

O CI do GitHub Actions é o portão de merge (`ci.yml`, que usa o workflow reutilizável
`rennanbastosc-source/quality-guard/.github/workflows/quality.yml@v1`). Esta skill existe
para o código chegar verde na primeira tentativa e, principalmente, com testes que provam
alguma coisa. O `pnpm quality` confere cobertura, não qualidade do teste: um teste que só
chama a função e checa `toBeDefined()` passa no gate e não protege nada. Essa parte é sua.

Nada aqui gera recibo local nem duplica o CI. O hook de commit só lembra (veja o fim).

## Projetos

O resto da skill está escrito para o sales-agent. Em outro repo, traduza para a tabela:

| | sales-agent | agentshop-cowork-discord |
| :--- | :--- | :--- |
| Entrypoint | `npx pnpm@9.15.4 quality` | `./scripts/quality.sh` (só precisa do `uv`) |
| CI | `ci.yml` (workflow reutilizável do quality-guard) | `.github/workflows/quality.yml`, job `Quality`, roda o mesmo script |
| Testes | vitest, libSQL `:memory:` com as migrations reais, diff coverage 100% | pytest em `tests/`, `Storage` com SQLite real em `tmp_path`; sem diff coverage (ainda) |
| Proibido | mock do banco | mock do `Storage`/`sqlite3`; rede real (Discord, Google, IA): use fakes (`SimpleNamespace`) e monkeypatch |
| Complexidade | ESLint CC ≤ 15, `LEGACY_COMPLEXITY_MAX` | ruff `C901` ≤ 15 no `pyproject.toml`; legado com `# noqa: C901` e o valor atual no comentário |
| Asserção fraca | `toBeDefined()` | `assert x`, `is not None`, só "não levantou exceção" |

No agentshop, o que mais quebra em produção e mais merece teste de borda: permissão por página
e dono da prévia (`tools.py`, `bot.on_interaction`), state e criptografia do OAuth
(`google_agenda.py`), painel e lembretes da agenda (fuso, dia inteiro, privacidade) e o SQLite.

## 1. Classifique o diff

```bash
git diff --cached --name-only        # ou: git diff --name-only origin/main...HEAD
```

| O diff toca | O que fazer |
| :--- | :--- |
| Só `vault/`, `*.md`, `*.txt` | Nada desta skill. Notas seguem o anti-drift da `obsidian-full-sb:vault-docs`. |
| `package.json`, `pnpm-lock.yaml`, `.npmrc`, `tsconfig*`, `eslint*`, `vitest.config.ts` | Sem teste novo, mas rode o entrypoint (seção 4): mudança de config quebra build e install sem tocar uma linha de código. |
| `infra/`, `.githooks/` | Entrypoint + `bash scripts/test-infra.sh` + `bash -n infra/*.sh`. |
| `backend/src`, `worker/src`, `dashboard/src` | Checklist completo (seções 2 a 4). |

## 2. Testes que provam alguma coisa

Toda mudança de comportamento em domínio, rota, service, worker, tool, skill ou timer pede
teste novo ou atualizado. Áreas onde isso é obrigatório no repo, porque um erro ali vira
mensagem errada para cliente real ou pedido inconsistente: inbound/socket Baileys, custódia do
`InboundBuffer`, kernel FSM (`conversationMachine`, `conversationTransition`), tools e guards,
skills por tenant, timers, checkout e RBAC.

Cubra, olhando o diff:

1. **Bordas do contrato:** `null`/`undefined`, vazio, zero, negativo, string longa, limites
   (fronteira HTTP com Zod, cálculos de carrinho/cupom, paginação, datas em BRT).
2. **Exceções:** tipo inválido, falta de permissão (`AGENT` vs `ADMIN` em rota nova sob
   `/api/t/:slug`), outro tenant (isolamento por `tenantId`), falha na fronteira externa
   (LLM/Jev, R2, Handy: timeout, 4xx/5xx, payload inválido) e **erro real de banco**
   provocado no libSQL em memória (`UNIQUE`, FK, `version_conflict` da transição).
3. **Ramos:** todo `if`/`else`, `switch`, ternário e `try`/`catch` adicionado ou alterado. O
   gate exige 100% das linhas e branches do diff em `backend/src`, `dashboard/src/lib` e
   `worker/src`.
4. **Asserção forte:** valor exato, estado lido de volta do banco depois da escrita, código
   ou mensagem exata do erro. `not.toThrow()`/`toBeDefined()` sozinhos não contam. Na FSM,
   confira `outcome.applied` e o `macroState` persistido, não só o retorno.

Regras de isolamento, que o lint também cobra em parte:

- Rota, service e repositório usam banco real: libSQL `:memory:` com as migrations de
  `backend/drizzle/` (helpers de `backend/tests/test-db.ts`). O ESLint bloqueia por AST
  `vi.mock`/`jest.mock` de módulos `db`/`drizzle`/`database`. Não contorne com objeto fake
  injetado.
- Mock só na fronteira: rede, LLM, relógio, aleatoriedade, runtime do framework.
- UI tocada em `dashboard/src` (fora de `lib/`): fica fora do denominador de cobertura, então
  lint, typecheck e build são o que segura; teste de UI quando houver suíte para a tela.
- Nunca enfraqueça asserção, apague teste ou baixe threshold para ficar verde. Os thresholds
  de `vitest.config.ts` são ratchet: só sobem.

## 3. Complexidade (CC ≤ 15)

O ESLint cobra `complexity ≤ 15` (`eslint.quality-rules.mjs`). Função nova ou alterada acima
disso: quebre por responsabilidade coesa (validação, decisão, mapeamento, persistência), não
com helper artificial só para baixar o número, e sem `eslint-disable`. Arquivo legado listado
em `LEGACY_COMPLEXITY_MAX` (`eslint.config.mjs`, `dashboard/eslint.config.mjs`): nunca aumente
o teto; ao refatorar, reduza ou remova a entrada.

## 4. Verificação

1. **Iterando:** só o check estreito do alvo, dentro do pacote:
   ```bash
   node_modules/.bin/vitest run <arquivo.test.ts>
   node_modules/.bin/tsc --noEmit
   node_modules/.bin/eslint <paths>
   ```
2. **Antes do commit:** o entrypoint **uma vez**, com a árvore pronta:
   ```bash
   npx pnpm@9.15.4 quality    # typecheck ×3, lint, build, test:scripts, coverage, diff-coverage
   ```
   Não há pnpm global. Worktree nova: `npx pnpm@9.15.4 install --frozen-lockfile` antes.
3. **Falhou:** corrija iterando no check estreito e repita o entrypoint (no máximo 3 rodadas;
   se persistir, pare e mostre a saída).
4. **Já rodou nesta árvore?** Não repita. A `create-pr` roda o mesmo entrypoint na seção 2:
   se você acabou de rodá-lo e a árvore não mudou, diga isso e reaproveite o resultado.

Relate o que rodou com o resultado real (testes, cobertura, diff coverage) e o que não rodou,
com o motivo. "Não rodou" escrito é melhor do que um verde presumido.

## O hook de commit

`scripts/commit_reminder.py` é um hook `PreToolUse` do Claude Code, registrado pelo próprio
plugin quality-guard (`hooks/hooks.json`, matcher `Bash`). Num `git commit` que leva código, ele recusa a **primeira** tentativa para
aquele conteúdo com a mensagem "🧪 quality-guard". Ao receber a mensagem:

- se a skill ainda não rodou para esse conteúdo, rode as seções 1 a 4 e depois repita o commit;
- se já rodou (por exemplo, a `create-pr` acabou de rodar o `quality` na mesma árvore), só
  repita o commit.

A segunda tentativa com o mesmo conteúdo passa: o hook não confere se os testes rodaram, só
garante que o lembrete chega antes do commit e não depois. Commit só de `vault/` ou markdown
não é interrompido. O estado fica em `~/.cache/quality-guard/reminded.json`.
Antigravity e Codex não leem esse hook; para eles valem o `AGENTS.md` e o CI.

Esta skill vive no plugin quality-guard (repo `rennanbastosc-source/quality-guard`, em
`skills/quality-guard/`), junto dos templates de CI e hooks que os projetos copiam. Mudança
nela vai para esse repo numa PR.
