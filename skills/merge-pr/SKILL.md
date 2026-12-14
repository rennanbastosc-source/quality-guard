---
name: merge-pr
description: >-
  Mergeia uma PR no GitHub depois de um pipeline de conferências: estado e branch de destino
  certos, base atualizada (rebase necessário?), CI verde no head, revisão automática do Kody
  (kody-ai, a camada de review LLM, paga por chamada) concluída no head e sem comentário em
  aberto, rodada de correção das
  threads com revisão incremental só do que foi corrigido, migration e efeitos de
  deploy, notas do vault; depois faz o merge travado no head conferido e a higienização
  pós-merge. Use sempre que o usuário pedir "mergeia", "faz o merge da #N", "pode mergear?",
  "mergeia quando o Kody aprovar", "/merge-pr", "pede o review do Kody", "corrigi as threads do Kody", ou perguntar se uma PR está pronta para merge
  (aí roda só as conferências, sem mergear). Não abre nem atualiza PR (isso é a create-pr).
---

# merge-pr

O merge é a operação mais difícil de desfazer do fluxo: dispara deploy (Vercel na `main`,
`deploy-worker.yml` se tocar `backend/`, `worker/` ou `infra/`) e o revert vira outra PR. Por
isso a skill confere tudo **contra o head atual da PR** antes, e o merge trava nesse head
(`--match-head-commit`): se alguém der push entre a conferência e o merge, o GitHub recusa.

## Autorização

- O usuário pedir o merge ("mergeia a #N", "mergeia quando o Kody aprovar", `/merge-pr N`)
  autoriza **o merge dessa PR**, condicionado ao pipeline passar, e a higienização pós-merge
  da branch dela (`AGENTS.md` §0, exceção permanente).
- Pergunta ("pode mergear?", "tá pronta?") **não** autoriza: rode as conferências, mostre o
  resultado e pare antes do passo 6.
- O pedido de merge também autoriza **esperar a revisão automática do Kody** e, se ela não
  começar ou for pulada, pedir uma revisão manual com `@kody start-review` (comentário na PR),
  seguindo as regras da seção 2.4. Pergunta ("pode mergear?") não autoriza comentário: diga que
  a revisão falta e ofereça pedir se a automática não iniciar.
- Exigem autorização específica, à parte: atualizar a branch (rebase + `push --force-with-lease`
  ou `gh pr update-branch`), commitar ou dar push de correção, aplicar migration em produção,
  qualquer outro comentário na PR, `@kody review --force`, resolver thread do Kody, `--admin`,
  `-D`, `--force`.
- "Mergeia assim mesmo" depois de você mostrar um bloqueio é autorização para aquele bloqueio
  específico. Registre no resumo qual foi aceito.

## 1. Fatos da PR

Os scripts desta skill ficam em `scripts/`, dentro do diretório base dela (o caminho que
aparece ao carregar a skill): `<base da skill>/scripts/`. Use esse caminho, e não um caminho
decorado, porque o plugin pode estar num checkout, numa worktree ou em outra máquina.

```bash
python3 <base da skill>/scripts/pr_facts.py <N>     # sem N: PR da branch atual
```

O script só lê e devolve JSON com estado, base/head, `head_sha`, quanto a branch está atrás da
base, checks do head, situação do Kody e o que o diff toca. Releia-o a cada volta do pipeline:
depois de qualquer push o head muda e tudo o que foi conferido antes deixa de valer.

## Projetos

| | sales-agent | agentshop-cowork-discord |
| :--- | :--- | :--- |
| CI no head | `ci.yml` e afins | job `Quality` (`.github/workflows/quality.yml`) |
| Kody (2.4) | sim, automático a cada push (`kodus-config.yml` da raiz prevalece sobre o painel) | sim, automático a cada push, com o mesmo `kodus-config.yml`: siga a 2.4 |
| Migration / deploy | migration antes do merge; `deploy-worker` dispara no merge | sem migration versionada; merge **não** faz deploy (o bot sobe pelo `Atualizar bot.command`, com autorização) |
| Vault | `vault/` do sales-agent, pelo MCP local `vault` do plugin obsidian-full-sb | `vault/` do agentshop-cowork-discord, pelo MCP local `vault` do plugin obsidian-full-sb |
| Histórico | `obsidian-full-sb:vault-historico` com `--repo ~/Documents/sales-agent` | `obsidian-full-sb:vault-historico` com `--repo ~/Documents/github/agentshop-cowork-discord` |

## 2. Conferências, na ordem

Pare no primeiro bloqueio, diga qual é e o que resolve. Itens marcados *espera* não são
bloqueio: aguarde e reconfira.

### 2.1 Estado e destino

- `state == OPEN` e não é draft.
- **Branch certa:** `base` == `default_branch` (`main` no sales-agent). PR contra outra base
  (ex.: uma feature branch) só segue se o usuário confirmar que é o destino pretendido: o merge
  numa base errada passa verde e só aparece quando alguém procura o código na `main`.
- `head` não é a própria base nem `main`/`master`; não é fork (`fork: false`).
- Sem label de bloqueio (`don't merge`, `do not merge`, `wip`, `blocked`).
- O título segue conventional commit em PT-BR (é o que vira o merge commit). Se não seguir,
  aponte; não bloqueia.

### 2.2 Base atualizada (rebase necessário?)

`base_check.behind` é quantos commits da base faltam na branch. O repo não tem branch
protection (GitHub Free), então o GitHub mostra `CLEAN` mesmo com a branch atrás: confie no
`behind`, não no `merge_state`.

- `behind == 0`: segue.
- `behind > 0`: a regra do repo é base sempre atual (nota `Fluxo Worktree PR e Merge`), porque
  o CI e o Kody validaram um tree que não é o que vai entrar. **Pare e peça autorização** para
  atualizar: `gh pr update-branch <N> --rebase` (ou rebase local + `git push --force-with-lease`).
  Depois da atualização o head muda: volte ao passo 1 e espere CI de novo. Se há threads do
  Kody para corrigir, faça o rebase e a correção na mesma rodada (2.4), para pagar uma
  revisão só.
- `merge_state == DIRTY` ou `mergeable == CONFLICTING`: conflito. Bloqueia; resolver é trabalho
  na branch (create-pr), não aqui.

### 2.3 CI

`checks.summary` do head:

- `pending` não vazio → *espera*. Aguarde em segundo plano, sem cadeia de `sleep`:
  ```bash
  timeout 1800 bash -c 'until [ -z "$(python3 <base da skill>/scripts/pr_facts.py <N> \
    | python3 -c "import json,sys;print(*json.load(sys.stdin)[\"checks\"][\"summary\"][\"pending\"])")" ]; do sleep 30; done'
  ```
  (`gh pr checks` sai com código 8 enquanto houver check pendente: não leia isso como falha.)
- `failed` não vazio → bloqueia. Abra o log (`gh run view <run> --log-failed`) e diga se a falha
  é da PR ou pré-existente (está vermelha também na `main`?). Mesmo pré-existente, mergear com
  CI vermelho exige o usuário aceitar explicitamente.

### 2.4 Kody (review LLM, pago por chamada)

O Kody é BYOK: cada revisão é uma chamada paga ao LLM e leva de 5 a 35 min. O dono aceitou esse
custo para que o Kodus revise automaticamente toda PR a cada push. O `kodus-config.yml` da raiz
define `automatedReviewActive: true` e `reviewCadence.type: automatic`; quando
`kodusConfigFileOverridesWebPreferences` está ligado no Kodus, o arquivo prevalece sobre o
painel. Cada push após uma correção também inicia uma revisão dos commits novos. A skill espera a
revisão automática no head; `@kody start-review` é fallback se a revisão não começar ou for
pulada, por exemplo numa PR que já estava aberta antes da configuração.

1. **Espere a revisão automática depois de 2.1 e 2.2 passarem** (destino certo, base atualizada),
   em paralelo com o CI. O check `Kody Code Review` e o monitor confirmam o andamento; não peça
   revisão manual só porque o check ainda não apareceu. O Kody não espera nem usa o resultado do
   CI (o estágio "Reading CI Results" só lê o estado do momento). O merge exige CI e Kody no
   mesmo head.
   - **Rebase antes, sempre:** base atrás (2.2) se resolve antes do pedido. Rebase depois da
     revisão muda o head inteiro e pode fazer o Kody revisar a PR toda de novo.
   - **CI falhou durante a revisão:** corrija na branch e, na mesma rodada, junte as threads
     que o Kody abrir. O push da correção inicia outra revisão automática incremental, cobrindo
     os commits novos.
2. **A revisão automática começou?** Use `kody.needs_request` e os fatos do check como sinais,
   mas não peça manualmente só porque `needs_request` é `true`: logo após um push pode ainda não
   haver check ou execução publicada.
   - `false` com `kody.check.state == success` no head → revisão concluída, vá ao item 3.
   - Check `pending` no head ou execução automática já encontrada pelo monitor → *espera*.
     Não peça outra revisão; cada revisão é uma chamada paga.
   - Check ausente logo depois do push → espere o Kodus iniciar a revisão automática. Acompanhe
     pelo check e pelo monitor abaixo, iniciado com o horário do push (o mesmo `--since` do item
     "Acompanhe com o monitor"): o horário do commit pode ser anterior ao push e fazer o monitor
     pegar a execução de um head antigo.
   - Check `skipped`/`neutral`, ou sem execução automática para esse head depois de confirmar
     que ela não começou (por exemplo, PR antiga sem push após a configuração) → se o pedido de
     merge autorizou o comentário, peça uma revisão manual uma vez:
     ```bash
     gh pr comment <N> --body "@kody start-review"
     ```
     Se o usuário só perguntou se a PR está pronta, não comente: mostre que a automática não
     iniciou e peça autorização para o fallback. **Nunca** `@kody review --force`: revisa a PR
     inteira de novo (só com autorização).
   - **Acompanhe com o monitor**, em segundo plano, logo depois do push (ou do pedido manual).
     Passe o horário do push ou do pedido manual em `--since`. O monitor mede o diff que o Kody
     vai revisar, estima o tempo pela faixa de
     tamanho e mostra o progresso **só na statusline** (`~/.claude/statusline/compose.cjs`), em
     duas linhas: tempo e ritmo contra a estimativa ("faltam ~6 min (até 17)") e a trilha das etapas
     ("✓ preparo › ● Generalist Agent › ○ publicação").
     Durante a revisão ele não escreve nada na sessão, para não interromper o trabalho: rode-o
     com o Bash em segundo plano (`run_in_background`), que avisa uma vez, quando ele sai.
     ```bash
     python3 <base da skill>/scripts/kody_progress.py <N> --since <horário do push ou pedido, ISO UTC>
     ```
     Siga com outras tarefas enquanto ele roda; não consulte a saída nem repasse progresso.
     A única linha que ele imprime é a do fim (`[Kody #N] ✅ concluído em 11m30s · commit … ·
     …`): repasse essa. Cliente sem statusline (Antigravity): acrescente `--narrate`, que
     imprime as frases e um aviso de ritmo a cada 5 min. A análise do agente costuma levar de
     8 a 20 min; passar da estimativa não é travamento. Saída: `0` concluída (siga ao item 3);
     `2` pulada → a revisão automática não revisou: com autorização, use o fallback manual uma
     vez; `1` erro → bloqueia e mostre a mensagem; `3` timeout → confira os fatos e o histórico:
     se nenhuma execução começou para este head, use o fallback manual uma vez se autorizado; se
     já começou, espere e não duplique; `4` `KODY_MONITOR_UNAVAILABLE` (sem `kodus`, sem login
     ou sem acesso): siga sem o monitor, esperando o check do Kody sair de `pending` no head, como no CI.
   - Confirme nos fatos que o check do Kody está `success` **no head** antes do item 3. O
     monitor escolhe a execução pelo horário (o commit revisado só aparece no fim), então os
     fatos continuam sendo a fonte de verdade. Check `skipped`/`neutral` ou resumo "BYOK
     Configuration Required" → o Kody não revisou: peça `@kody start-review` uma vez, se
     autorizado, e aguarde o resultado.
3. **Threads em aberto:** o check verde **não** significa "sem problemas", só que a revisão
   terminou. Os achados ficam em threads inline: foi assim que a PR #151 entrou com 7
   comentários medium não lidos. `kody.unresolved` lista as threads não resolvidas, com
   severidade, arquivo, linha, título e `on_head` (feita no head atual ou num commit anterior).
   - Qualquer thread `critical`/`high` → bloqueia.
   - `medium`/`low`/`unknown` → também pare e mostre a lista. O usuário decide, por thread:
     corrigir ou aceitar ("mergeia assim"). Não resolva threads nem as declare irrelevantes
     por conta própria.
   - Thread de commit anterior (`on_head: false`) pode já estar corrigida: abra o arquivo no
     head e diga se o problema persiste, em vez de ignorá-la ou bloquear às cegas.
4. Leia o último resumo do Kody (`kody.summaries`) para ver se ele aponta algo que não virou
   thread.

#### Rodada de correção das threads

Quando o usuário decide corrigir, a rodada seguinte do Kody deve custar só o tamanho da
correção. A revisão incremental cobre **tudo** o que entrou desde a última revisão, então:

- **Todas as threads escolhidas num commit só**, sem mudança alheia a elas (refatoração,
  "já que estou aqui"). O que não é correção de thread vai noutra PR ou é revisado à parte.
- **Um push só.** Corrigiu, rodou `pnpm quality`, pediu autorização de commit e de push
  (`AGENTS.md` §0), empurrou uma vez. Cada push dispara uma nova revisão automática paga; junte
  todas as correções antes de empurrar.
- **Rebase junto.** Se a base andou (2.2), faça o rebase na mesma rodada, antes do push da
  correção. Rebase depois da revisão muda o head e pede outra rodada; em rebase com conflito o
  Kody pode não conseguir comparar com o diff anterior e revisar a PR inteira.
- Depois do push, volte ao passo 1 (fatos novos) e espere a revisão automática, como no item 2,
  em paralelo com o CI do head novo. Peça `@kody start-review` apenas se ela não começar ou
  ficar pulada.

### 2.5 Conteúdo e deploy

- `touches.migration` → a nota `Fluxo Worktree PR e Merge` exige aplicar a migration
  **aditiva** em produção **antes** do merge, com autorização explícita. Pergunte se já foi
  aplicada; sem confirmação, bloqueia. Não aplique daqui.
- `touches.worker_deploy` → o merge dispara o `deploy-worker.yml`: cite isso no resumo.
- Env nova no diff (`.env.example`): só vale em deployment novo; cite onde configurar.
- **Vault (anti-drift):** se a PR muda código coberto por nota, as notas têm de entrar nela.
  Nota que fica para depois vira uma PR de docs a cada merge. Rode a conferência sobre o tree
  da PR, numa worktree no `head_sha` (o script lê as notas do `vault/` desse checkout; no
  checkout principal ele leria as notas da `main`):
  O `drift_check.py` vem do plugin **obsidian-full-sb** (dependência deste plugin): `<obsidian-full-sb>` é a raiz dele, dois níveis acima do diretório base de qualquer skill `obsidian-full-sb:*` (`<base da skill vault-docs>/../..`). Sem esse plugin instalado, diga ao usuário que a conferência de drift não rodou.
  ```bash
  git fetch -q origin <head> && W=$(mktemp -d) && git worktree add -q --detach "$W" <head_sha> \
    && {
      if timeout 300 python3 <obsidian-full-sb>/scripts/drift_check.py commits --repo "$W" --range origin/<base>..<head_sha>; then
        commits_status=0
      else
        commits_status=$?
      fi
      if timeout 300 python3 <obsidian-full-sb>/scripts/drift_check.py index --repo "$W" --base origin/<base>; then
        index_status=0
      else
        index_status=$?
      fi
      git worktree remove --force "$W"
      echo "commits_status=$commits_status index_status=$index_status"
      test "$commits_status" -eq 0 && test "$index_status" -eq 0
    }
  ```
  Se a worktree da PR existir e estiver limpa no `head_sha`, rode o mesmo bloco nela: `W` é o
  caminho dessa worktree, sem `git worktree add` nem `git worktree remove`, e o `echo` do
  status continua. A última linha,
  `commits_status=N index_status=N`, faz parte da saída esperada e diz como cada comando
  terminou. Leia assim:
  - status 0 nos dois, com "nenhuma nota a revisar" e `modo …` sem linhas `arquivo novo sem
    nota:` → ok;
  - nota listada por `commits` → pare e mostre ao usuário;
  - cada linha `arquivo novo sem nota: <caminho>` do `index` é um item de `new_uncovered`:
    pare e mostre esses arquivos. O remédio é cobrir cada arquivo em `covers` de uma nota de
    módulo existente ou nova (skills `obsidian-full-sb:vault-indexacao` ou `vault-docs`).
    `ignore_index_paths` só com o caminho exato do arquivo (nunca um padrão amplo), com
    autorização explícita do usuário e a exceção registrada no corpo da PR;
  - qualquer outra coisa (status 124 de timeout, status diferente de 0 sem as linhas acima,
    stderr, saída vazia, `drift_check.py` antigo sem `--base`) quer dizer que **a conferência
    não rodou**: o merge fica bloqueado (falha fechada), mas não entre em rodada de correção.
    Diga ao usuário qual comando falhou, com o status e a saída, e só mergeie se ele aceitar
    explicitamente.

  Nota ou arquivo pendente se corrige na branch da PR: confira a prévia de
  `drift_check.py transport --to <worktree> --note <nota>`, aplique a cópia com `--apply`,
  faça novo push e rode o ciclo de CI e Kody novamente. Não mergeie para abrir outra PR
  depois. Mergear assim mesmo só se o usuário aceitar explicitamente. Nesse caso, registre
  no resumo que a PR seguinte de docs foi uma escolha.

## 3. Resumo antes do merge

Mostre em poucas linhas, por etapa: ✅ / ⏳ / ⛔ com o motivo. Exemplo:

```
#152 docs: atualiza notas do vault após a PR #151 → main (head b27a818)
✅ destino main · atualizada (0 atrás) · CI 4/4 · Kody concluído (2 revisões: inicial + correções), 0 thread aberta
ℹ️ só vault/; merge dispara Vercel (sem mudança de bundle), sem deploy do worker
```

Se houve autorização de merge e tudo está ✅ (ou o bloqueio foi aceito explicitamente), siga.
Se foi só pergunta, pare aqui.

## 4. Merge

```bash
gh pr merge <N> --merge --match-head-commit <head_sha>
gh pr view <N> --json state,mergeCommit -q '.state+" "+.mergeCommit.oid'
```

Merge commit é o padrão do repo (nem squash, nem rebase). Falhou porque o head mudou: volte
ao passo 1, sem forçar. Nunca use `--admin`.

## 5. Pós-merge (pré-autorizado para a branch desta PR)

1. **Checkout principal com vault sujo:** o MCP local `vault` grava no `vault/` do checkout
   principal, e o `git pull` recusa arquivo local modificado. Para cada arquivo modificado em
   `vault/`, compare o **conteúdo** com a base mergeada
   (`git show origin/<base>:<arquivo> | cmp -s - <arquivo>`; não compare saídas de `git diff`,
   cujos prefixos `a/` e `i/` diferem entre configurações) e só restaure os idênticos
   (`git restore -- <arquivo>`). Arquivo diferente é edição que ainda não está em PR nenhuma:
   deixe como está e avise. Nota nova (não rastreada) idêntica à que entrou na base pode ser
   apagada antes do pull, porque o pull não sobrescreve arquivo não rastreado; diferente, fica.
2. `git switch main && git pull --ff-only`.
3. Worktree da PR: rode `git -C <worktree> status --short --ignored` **antes** de remover.
   - Só artefato gerado (`node_modules`, `dist`, `coverage`) → `git worktree remove --force`.
   - Fonte não commitada → pare e mostre.
   - Limpo → `git worktree remove` sem `--force`.
   Depois `git worktree prune`.
4. `git branch -d <head>` (com `-D` só com autorização) e
   `git push origin --delete <head>` se o remoto ainda tiver a branch (senão `git fetch --prune`).
5. Confirme `git worktree list`, `git branch` e `git status --short`.

Se o hook `🔁 obsidian-drift` disparar depois do pull, a conferência 2.5 deixou passar algo
(ou o drift foi aceito). Diga isso ao usuário antes de tratar pela skill
`obsidian-full-sb:vault-docs`, para o furo aparecer em vez de virar rotina.

### Histórico de merges no vault

Depois da higienização, registre a PR no histórico documental pela skill
`obsidian-full-sb:vault-historico`: um bloco na nota diária do dia do merge (fuso BRT) e uma linha no
índice `10-Daily/_Historico-Merges.md`. O pedido de merge já cobre essa escrita local no vault
(decisão do operador em 2026-12-08). Ela fica no checkout principal e sobe depois numa PR
`docs:` periódica, que exige autorização como qualquer PR. Rode o `status` da skill: além da PR
recém-mergeada, ele mostra merges anteriores que ficaram sem registro, e eles entram junto.
Com o MCP `vault` fora, não grave no disco: diga no resumo que o registro ficou pendente.

## 6. Resumo final

Curto: PR, merge commit, o que foi conferido, o que foi aceito com ressalva (e por quem), o
que o merge disparou (Vercel; `deploy-worker.yml`; migration aplicada antes) e a higienização
feita, inclusive o que ficou sujo no checkout principal e por quê, e se a PR entrou no
histórico de merges do vault (ou por que ficou pendente).
