---
name: create-pr
description: >-
  Abre (ou atualiza) o Pull Request da branch atual no ChatBotRDO (sales-agent) ou no
  agentshop-cowork-discord com as checagens do repo — rebase em origin/main, gate
  (`pnpm quality` ou `./scripts/quality.sh`), contrato API Hono ↔ dashboard e migration
  Drizzle (sales-agent), anti-drift Obsidian × código (AGENTS.md §4)
  — corpo que um revisor entende sem perguntar nada (origem, desenho, casos de
  borda com o teste que os cobre, como testar, dependências de deploy), sem
  rascunho e declarando o que não rodou. Use sempre que o
  usuário pedir "abre o PR", "cria a PR", "manda pra revisão", "sobe isso como
  PR", "/create-pr", "atualiza a descrição do PR", ou quando uma entrega de
  código estiver pronta para revisão, mesmo que ele não diga "PR". Não faz merge.
---

# create-pr

O `AGENTS.md` §0 exige autorização explícita para commit, rebase/amend, push,
force-push e PR. **O usuário pedir esta skill (ou "abre o PR") é essa
autorização** para preparar a branch, commitar, fazer rebase (em branch ainda
não publicada), dar push normal e abrir/atualizar o PR desta entrega — e só
para isso. Se a skill disparou sem o usuário ter
pedido PR (entrega pronta, mas ninguém disse "abre"), mostre o que vai entrar e
pergunte antes de commitar.

Exigem autorização específica à parte:

- `git push --force-with-lease` se a branch **já foi publicada** e o rebase
  reescrever histórico remoto (§0 e nota `Fluxo Worktree PR e Merge`; alternativa: `gh pr update-branch`,
  também mediante autorização);
- `git reset` na `main` (caso haja commit local na `main` a mover antes);
- responder ou resolver comentários de revisão, comentar em
  issue de origem, criar issue;
- `gh pr merge --merge` (nota `Fluxo Worktree PR e Merge`), aplicar migration em produção (mesma nota),
  `--force`/`-D`, push na `main`. Nunca rode `gh pr merge` daqui.

## Projetos

O texto abaixo descreve o sales-agent. No **agentshop-cowork-discord** (bot do Discord em Python):

| Seção | No agentshop-cowork-discord |
| :--- | :--- |
| 2. Checagens | `./scripts/quality.sh` (ruff CC ≤ 15 + pytest). Não existem `check-production-checkout.sh`, `test-infra.sh`, migration Drizzle nem contrato API ↔ dashboard: pule essas subseções. |
| Mudança no SQLite | `storage.py` cria as tabelas com `create table if not exists`: coluna nova em tabela existente não aparece no banco do volume do Railway. Exija migração explícita (`alter table`) e teste com banco antigo. |
| Anti-drift | Notas em `40-Projects/agentshop-cowork-discord/docs/` do vault deste repo, lidas pelo MCP local `vault` do plugin obsidian-full-sb. |
| Kody | Revisão automática a cada push, configurada pelo `kodus-config.yml` da raiz (o arquivo prevalece sobre o painel); BYOK por chamada, custo aceito pelo dono; escreve só em comentários, sem resumo no corpo da PR. |
| Dependências e deploy | Merge não faz deploy. Se a PR toca `assistente/`, diga no corpo que o deploy é o `Atualizar bot.command` depois do merge, e se precisa de variável nova no Railway. |
| Gate no corpo | "`./scripts/quality.sh`: verde (N testes)". |

## Para quem o PR é escrito

O revisor não participou do desenvolvimento. O PR tem de
deixá-lo entender o problema, a mudança, os riscos e como testar sem abrir outra
conversa. Por isso: seja específico ("adiciona `POST /api/t/:slug/coupons`", nunca
"melhorias diversas"), explique o comportamento e não a lista de arquivos (a aba
*Files* já mostra), e não esconda nada — checagem pulada, achado pendente ou
caso não coberto aparecem no corpo. Um PR que parece mais redondo do que é
custa mais caro na revisão do que um que admite o buraco.

## 0. Onde estou

```bash
git branch --show-current
git status --short
gh pr view --json number,url,state,body,baseRefName 2>/dev/null   # já existe PR desta branch?
gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null # se ainda não há PR
git worktree list
ls .github/PULL_REQUEST_TEMPLATE.md 2>/dev/null       # hoje não existe; se aparecer, o corpo segue ele
```

- Na `main`: não abra PR dali (`.githooks/pre-push` bloqueia). Rode
  `git fetch origin` e leve o trabalho para uma branch própria
  (`git switch --no-track -c <tipo>/<assunto>` carrega arquivos não commitados;
  se houver commit local na `main`, mova-o para a branch e peça autorização
  antes de devolver a `main` para `origin/main` com `reset`). Prefira worktree
  próprio (nota `Fluxo Worktree PR e Merge`) se a árvore principal tiver outro trabalho. Nomes: `feat/…`,
  `fix/…`, `chore/…`, `docs/…`, `refactor/…`, `test/…`, `ci/…`.
- Já existe PR aberto: **atualize** esse PR (push + `gh pr edit --body-file`,
  preservando blocos de bot — ver seção 4), não abra outro.
- Arquivos sujos que não são desta entrega: não commite; cite no resumo final.

## 1. Commit e rebase

1. Commite o que é da entrega em conventional commit PT-BR (`feat:`, `fix:`,
   `refactor:`, `docs:`, `chore:`, `ci:`, `test:`), corpo explicando o porquê
   (inclua co-autoria apenas se configurada/pedida na sessão). Adicione arquivos
   pelo nome; nunca `.env*`, `*.db`, `staging.db`, `local.db`, dumps ou segredo.
   Arquivos de texto em LF (sem CRLF).
2. `git fetch origin && git rebase origin/main`. Conflito mecânico: resolva;
   se envolver decisão de comportamento, pare e pergunte. Se a branch já estava
   publicada e o rebase alterou commits remotos, **pare e peça autorização**
   para `git push --force-with-lease` (ou use `gh pr update-branch`).

O rebase vem antes das checagens para que elas rodem sobre o que de fato vai
entrar na `main`.

## 2. Checagens (bloqueiam o PR se falharem)

Diff com código: siga antes a skill **`quality-guard`** (checklist de testes, bordas,
asserções e complexidade sobre o diff). Ela roda o mesmo `pnpm quality` abaixo; se já rodou
nesta árvore (por exemplo, no lembrete "🧪 quality-guard" do commit), reaproveite o resultado
em vez de rodar de novo, e diga isso na *Validação*. Diff só de `vault/` ou markdown dispensa
a skill e a suíte, salvo `check-production-checkout.sh`.

```bash
git diff --name-only origin/main...HEAD
bash scripts/check-production-checkout.sh
npx pnpm@9.15.4 quality    # typecheck ×3, lint (CC ≤ 15, sem mock de DB), build, test:scripts, coverage, diff-coverage 100%
```

Não há pnpm global; sem `node_modules`, rode antes
`npx pnpm@9.15.4 install --frozen-lockfile`. Se o diff toca `infra/` ou
`.githooks/`, rode também:

```bash
bash scripts/test-infra.sh
bash -n infra/setup-vm.sh infra/make-cloud-init.sh infra/deploy-poll.sh
git ls-files -s .githooks/pre-push | grep -q '^100755'
```

Falhou: corrija se a causa for desta entrega e commite; se for pré-existente ou
exigir decisão, pare e relate com a saída do erro. Não abra PR vermelho "para o
CI ver", não afrouxe asserção nem baixe threshold (ratchet), não aumente
`LEGACY_COMPLEXITY_MAX`.

### Migration

Se o diff mexe em `backend/src/db/schema.ts` ou `backend/drizzle/`:

- migration nova versionada em `backend/drizzle/` (`cd backend && npx drizzle-kit generate`, lembrando que snapshots do `drizzle-kit` só existem até `0001` e as demais foram escritas à mão; nunca `drizzle-kit push` e nunca edite migration antiga), **aditiva** — destrutiva só numa PR seguinte;
- os testes já rodam as migrations reais em `:memory:`, então o `quality` cobre;
- nota do Second Brain afetada atualizada (schema/migration → `Fluxo e Arquitetura` e `Estado Atual`; anti-drift do `AGENTS.md` §4);
- no corpo (*Dependências e deploy*) e no resumo final, lembre que a nota `Fluxo Worktree PR e Merge` exige aplicar a migration em produção
  **antes** do merge, com autorização explícita. Não aplique daqui.

### Contrato API ↔ dashboard

Rota sem chamador e ação de UI sem rota são o mesmo defeito (nota `Fluxo Worktree PR e Merge`: "backend sem
a rota que o consome, ou UI sem a action ligada, não é entrega").

- Rota nova/alterada em `backend/src/http/app.ts`: procure o consumidor em
  `dashboard/src/` (`git grep -n '<caminho>' dashboard/src`). Sem chamador →
  bloqueia: implemente o consumo ou pergunte. Exceção só para rota que nunca
  terá UI por desenho (webhook, health, callback). "O consumidor vem no próximo
  PR" não é exceção.
- Rota nova sob `/api/t/:slug` declara `requireModule()` e a regra de papel, com
  teste `AGENT` vs `ADMIN` (nota `Invariantes Tecnicos`, RBAC). Faltou → bloqueia.
- Ação de UI que implica persistência sem rota correspondente → bloqueia.

### Anti-drift Obsidian × código (AGENTS.md §4)

A documentação vive só no Second Brain (`40-Projects/sales-agent/docs/`, índice em
`_Docs-Index.md`). Confira o diff contra as notas afetadas e atualize-as na mesma
tarefa, subindo `updated` e `verified_against: <sha>` no frontmatter:

- estado, evento ou tool por estado da FSM → `Kernel FSM - Estados Eventos e Tools`;
- fluxo, handler ou schema → `Fluxo e Arquitetura`;
- env → `.env.example` + `Variaveis de Ambiente`;
- comando ou estrutura → `Comandos Setup e Verificacao`;
- workflow ou deploy → `Runbook Infra Azure`;
- regra de negócio → ADR em `docs/adr/` do vault;
- estado do projeto (PRs, worktrees) → `Estado Atual`.

Depois, confira com o script, na worktree da branch (ele lê as notas do `vault/`
da própria branch):

O `drift_check.py` vem do plugin **obsidian-full-sb** (dependência deste plugin): `<obsidian-full-sb>` é a raiz dele, dois níveis acima do diretório base de qualquer skill `obsidian-full-sb:*` (`<base da skill vault-docs>/../..`). Sem esse plugin instalado, diga ao usuário que a conferência de drift não rodou.

```bash
timeout 300 python3 <obsidian-full-sb>/scripts/drift_check.py commits --range origin/<base>..HEAD
timeout 300 python3 <obsidian-full-sb>/scripts/drift_check.py index --base origin/<base>
```

`<base>` é o `baseRefName` da PR existente; numa PR nova, use a branch padrão
do repositório. Os dois comandos usam a mesma base e rodam na worktree da branch.
Leia a saída assim (o gate falha fechado):

- `commits`: "nenhuma nota a revisar" → ok; linhas `- [[nota]]` → **bloqueia a PR**
  até as notas serem corrigidas.
- `index`: linha `modo …` sem nenhuma `arquivo novo sem nota: <caminho>` → ok; cada
  linha `arquivo novo sem nota:` é um item de `new_uncovered` e **bloqueia a PR**.
  Cubra o arquivo em `covers` de uma nota de módulo existente ou nova (skills
  `obsidian-full-sb:vault-indexacao` ou `vault-docs`), confira a prévia de
  `transport --to "$PWD" --note "<nota>"`, aplique a cópia com `--apply` e rode as
  duas conferências de novo. Se o arquivo não precisa de nota, `ignore_index_paths` no
  `.obsidian-vault.toml` desta branch só com o caminho exato do arquivo (nunca um padrão
  amplo, que desligaria o gate nas PRs seguintes), com autorização explícita do usuário e a
  exceção registrada no corpo da PR. Depois rode `index` de novo.
- Qualquer outra saída (status diferente de 0 sem essas linhas, `timeout` com código
  124, stderr, saída vazia, `drift_check.py` antigo que não conhece `--base`) quer
  dizer que **a conferência não rodou**: não abra a PR como se estivesse limpa e não
  mexa em notas. Pare e diga ao usuário qual comando falhou, com o status e a saída.

Sem essa checagem, a nota seria criada depois do merge no checkout principal e
arrastada pela PR seguinte. Na versão do plugin `obsidian-full-sb` com esse gate,
o hook `pre-push` bloqueia arquivo novo sem nota; esta skill antecipa o bloqueio no
fluxo da PR.

Para as notas apontadas por `commits`, siga `obsidian-full-sb:vault-docs`: edite
pelo MCP, leve só as notas desta branch para a worktree e rode as conferências
de novo:

```bash
python3 <obsidian-full-sb>/scripts/drift_check.py transport --to "$PWD"          # prévia
python3 <obsidian-full-sb>/scripts/drift_check.py transport --to "$PWD" --apply  # copia
```

Não copie o vault inteiro: o checkout principal pode ter notas de outra frente,
e o `transport` lista essas como "fica". Se a nota não muda, basta subir
`verified_against`. Não deixe para "uma PR de docs depois do merge": é isso que
fazia cada merge gerar mais uma PR. O `pre-push` do git e o hook do Claude
bloqueiam o push e o `gh pr create` enquanto houver nota pendente; se eles
recusarem, a causa é esta seção. Não use `--no-verify`.

Não recrie documentação dentro do repositório. Divergência que seja bug →
registre um achado (skill `obsidian-full-sb:vault-achados`), não corrija fora do escopo.

### Achados fora do escopo

Risco residual, limitação ou achado de revisão não resolvido aqui: não corrija
no diff; peça autorização para registrar como issue
(`gh issue create --body-file`) — seguindo o padrão do repo (separar `[VERIFICADO]`
com `arquivo:linha` e commit de `[NÃO VERIFICADO]`, delimitar escopo e dar
comandos/comportamento atual vs esperado) — e cite no corpo do PR. Nada a
registrar é resposta válida.

## 3. Contexto para o corpo

Junte o material antes de escrever; o corpo é um resumo dele, não uma
reconstrução de memória.

```bash
git log --oneline origin/main..HEAD
git diff --stat origin/main...HEAD
git diff --name-status origin/main...HEAD
```

- **Origem.** Procure o número da issue no nome da branch, nas mensagens de
  commit e na conversa (`gh issue view <n> --json title,body,labels`). Dela saem
  o problema e os critérios de aceite. `Closes #<n>` (fecha no merge e
  substitui comentar na issue) só quando todos os critérios de aceite estão
  marcados no corpo; com qualquer um desmarcado ou sem prova, `Refs #<n>`
  dizendo o que falta. Sem issue, a origem pode ser um ADR ou plano no
  vault (`docs/adr/`, `Plano QA Customer`), um achado (`60-Achados/`) ou um PR
  anterior — cite o que houver; se não houver nada, o *Por quê* explica sozinho.
- **Desenho.** Se houve escolha entre abordagens (na conversa, no ADR ou no
  plano), anote a escolhida e a descartada com o motivo. É o que mais poupa
  pergunta na revisão.
- **Casos de borda.** Liste os comportamentos que a mudança promete e, para
  cada um, o teste que o prova. Confirme no `HEAD` que o teste existe com esse
  nome — testes mudam de nome durante a implementação, e citar um que sumiu é
  pior que não citar:

  ```bash
  git grep -n "<nome do it/test>" -- '<arquivo de teste>'
  ```

  Caso sem teste aparece como "sem teste" (e justificado), não some da tabela.
  Mudança em kernel FSM, tools, skills, timers, checkout, RBAC ou custódia do
  `InboundBuffer` sempre tem essa tabela; refactor ou docs puro dispensa.

## 4. Push e PR

Escreva o corpo num arquivo novo, no scratchpad desta sessão, com nome que inclua a branch e
a hora, com `/` da branch trocada por `-` para não virar subpasta (ex.: `feat/qdg-003` →
`<scratchpad>/pr-body-feat-qdg-003-<AAAAMMDD-HHMMSS>.md`). Nos comandos abaixo,
`<corpo>` é esse caminho **literal**, repetido em cada bloco: cada chamada do Bash abre um shell
novo, então uma variável definida num bloco (`body=...`) chega vazia no seguinte.

```bash
git push -u origin HEAD            # só use --force-with-lease com autorização explícita (nunca --force)
gh pr create --base main --title "<título>" --body-file "<corpo>" [--label <label>…]
gh pr view --json number,url,title,body,labels   # confira que título e corpo são os desta entrega
```

Use `--body-file`, nunca `--body "..."`: crase, aspas e `$` quebram no shell. O
arquivo é sempre novo, nunca um nome fixo como `pr-body.md`: outra sessão rodando ao
mesmo tempo pode ter deixado um arquivo com esse nome. Sem scratchpad, crie o arquivo com
`mktemp "${TMPDIR:-/tmp}/pr-body.XXXXXX"` (funciona no GNU e no macOS; `--suffix` é só GNU)
e use o caminho impresso.

**Título**: conventional commit PT-BR, igual ao commit principal.

**Labels**: só as que já existem (`gh label list`); não crie label. Em geral
uma de tipo (`bug`, `enhancement`, `documentation`, `tech-debt`) e, se couber,
uma de área (`security`, `architecture`, `operations`, `product`). Na dúvida,
nenhuma.

**Corpo**, em português, frases curtas, sem inventar o que não foi feito.
Seções marcadas *(se houver)* saem inteiras quando não se aplicam — não deixe
título vazio nem "N/A".

```markdown
## Por quê

<problema ou objetivo em 1–3 parágrafos curtos; origem: issue/ADR/plano/achado/PR>

<Closes #n ou Refs #n, conforme a seção 3; sem issue, a linha sai>

## Desenho  *(se houver)*

**Abordagem:** <uma frase>
**Descartado:** <alternativa> — <por quê>

## O que muda

<1–2 frases do efeito funcional: o que o cliente/operador/agente passa a ver ou fazer>

- **`<arquivo ou área>`**: <o que mudou e por quê>

## Casos de borda  *(se houver)*

| Situação | Comportamento esperado | Coberto por |
|---|---|---|
| <situação reproduzível> | <o que acontece> | `<arquivo.test.ts>` — "<nome do teste>" |

## Critérios de aceite  *(se houver issue com critérios)*

- [x] <critério atendido>
- [ ] <critério pendente — por quê e onde fica (issue)>

## Validação

- <cada comando da seção 2 que rodou, com o resultado real>
- **Testes novos/alterados:** <arquivos>
- **Como testar manualmente:** <passos numerados até o resultado esperado — ex.: `pnpm e2e:server` + `pnpm dev`, login na conta E2E, tela X, ação Y, resultado Z>
- **Não testado:** <o que ficou de fora: Turso remoto, Baileys real, LLM real, R2, Handy>

## Dependências e deploy  *(se houver)*

- <migration a aplicar em produção antes do merge>
- <env nova: `.env.example` atualizado; onde configurar (VM / Vercel) e que só vale em deployment novo>
- <depende de / bloqueia PR #N>

## Evidências  *(se houver mudança visual no dashboard)*

<screenshots antes/depois, ou o que observar no preview da Vercel>

## Riscos e limitação conhecida  *(se houver)*

<riscos, achados não resolvidos, issues abertas>
```

O corpo publicado é texto final, lido por quem não tem o seu contexto. Nada
de rascunho nele: nenhum marcador do template (`<…>`), `TODO`, "a preencher",
`N/A`, comentário HTML com instrução ou nota para si mesmo. Se falta uma
informação (resultado de um comando, nome de teste, screenshot, critério da
issue), não reserve lugar para ela: escreva o que se sabe e declare a falta
como fato — "`pnpm quality`: não rodou nesta sessão", "screenshots: não foram
feitas", "issue #N: não consegui ler (erro do `gh`)". Um buraco declarado o
revisor avalia; um marcador vazio ele não sabe se é esquecimento ou se é para
ignorar. Releia o arquivo do corpo antes de publicar procurando `<` e `TODO`.

Na *Validação* só entra o que rodou nesta sessão, com o resultado real. O que
não rodou aparece com essas palavras — "não rodou" — e, se souber, o motivo. Instruções de teste manual sempre existem: se a mudança não tem
caminho manual (refactor interno, só teste), diga isso numa linha em vez de
omitir. SHA de merge e prova de deploy não entram (vão em comentário na PR,
depois do merge). Se o harness define uma linha de atribuição para PRs, ela
fecha o corpo.

### Atualizar o corpo sem apagar blocos de bot

O Kody escreve só em comentários: o resumo dele na descrição está desligado
(`summary.generatePRSummary: false` no escopo global do Kodus e no
`kodus-config.yml`). Se uma PR nova aparecer com o corpo reescrito por ele, a
config voltou: confira com `kodus config remote show <owner>/<repo>` e avise o
usuário, em vez de só reescrever o corpo.

PRs antigas ainda têm o bloco dele, entre `<!-- kody-pr-summary:start -->` e
`<!-- kody-pr-summary:end -->`, e outros bots podem escrever no corpo entre
marcadores HTML. `gh pr edit --body-file` substitui o corpo
inteiro, então leia o corpo atual e recoloque esses blocos, intactos, no fim do
novo:

```bash
gh pr view --json body --jq .body \
  | sed -n '/<!-- kody-pr-summary:start -->/,/<!-- kody-pr-summary:end -->/p' > "<corpo>.bot"
[ -s "<corpo>.bot" ] && { printf '\n' >> "<corpo>"; cat "<corpo>.bot" >> "<corpo>"; }
gh pr edit --body-file "<corpo>"
```

Se o corpo atual tiver outro bloco entre marcadores `<!-- …:start -->` /
`<!-- …:end -->` que você não escreveu, preserve-o do mesmo jeito. Não edite o
texto dentro desses blocos: o bot o regenera.

## Resumo final ao usuário

Curto: link do PR, título, tamanho (arquivos, +/−), labels, o que as checagens
rodaram e deram, o que não rodou, issues abertas, arquivos que ficaram de fora do commit e o que o merge
vai disparar (dashboard via integração Git nativa da Vercel; `deploy-worker.yml`
se tocar `backend/`, `worker/` ou `infra/`; migration a aplicar antes, se
houver). Termine lembrando que o merge (`gh pr merge --merge`) só acontece
quando ele pedir, e que a higienização pós-merge (`AGENTS.md` §0) já está
autorizada.
