---
type: project
created: 2026-12-11
updated: 2026-12-13
status: active
project: "quality-guard"
module: "merge-pr"
verified_against: "5c51f8e"
covers:
  - "skills/merge-pr/SKILL.md"
  - "skills/merge-pr/evals/**"
  - "skills/merge-pr/scripts/pr_facts.py"
  - "tests/python/test_pr_facts.py"
  - "tests/python/fixtures/gh_pr7.json"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/merge-pr
---

# Skill merge-pr

## Objetivo
Mergeia uma PR depois de um pipeline de conferências feitas contra o **head atual**: estado e destino, base atualizada, CI verde, revisão do Kody concluída e sem thread aberta, migration e deploy, anti-drift do vault. O merge trava nesse head (`--match-head-commit`), e a skill faz depois a higienização pós-merge e o registro no histórico do vault. Não abre nem atualiza PR: isso é da [[Skill create-pr]].

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `skills/merge-pr/SKILL.md:24` | autorização: o pedido de merge cobre o merge condicionado, a espera pela revisão automática e o fallback `@kody start-review` se ela não começar ou for pulada, além da higienização; commit, push, rebase, `--admin` e `--force` exigem autorização à parte |
| `skills/merge-pr/SKILL.md:47` | passo 1, fatos da PR pelo `pr_facts.py` (relidos a cada volta do pipeline) |
| `skills/merge-pr/SKILL.md:56` | tabela "Projetos": CI, Kody, migration/deploy e vault de cada repo atendido |
| `skills/merge-pr/SKILL.md:69` | 2.1 estado e destino; `:80` 2.2 base atualizada (confia no `behind`, não no `merge_state`); `:96` 2.3 CI |
| `skills/merge-pr/SKILL.md:110` | 2.4 Kody: esperar a revisão automática a cada push, em paralelo com o CI, acompanhar com o [[Monitor do Kody]], usar `@kody start-review` só como fallback e tratar as threads; rodada de correção em um push |
| `skills/merge-pr/SKILL.md:212` | 2.5 conteúdo e deploy: migration antes do merge, `deploy-worker`, anti-drift com `drift_check.py commits` e `index --base origin/<base>` numa worktree no head |
| `skills/merge-pr/SKILL.md:241` | `new_uncovered` lista arquivo sem nota e bloqueia o merge até a correção na branch da PR (`covers`, ou `ignore_index_paths` por caminho exato com autorização) |
| `skills/merge-pr/SKILL.md:271` | 4, merge com `gh pr merge --merge --match-head-commit`; `:281` 5, pós-merge; `:305` histórico de merges no vault |
| `skills/merge-pr/scripts/pr_facts.py:43` | `main`: coleta só lendo e imprime JSON (`pr`, `default_branch`, `base_check`, `checks`, `kody`, `touches`) |
| `pr_facts.py:62` | `behind` pela API `compare` do GitHub (sem checkout local) |
| `pr_facts.py:87` | threads de revisão por GraphQL, com severidade tirada do badge (`SEVERITY_RE`) e `on_head` |
| `pr_facts.py:105` | comentários paginados: resumos do Kody e pedidos `@kody start-review`/`review` com `after_head` |
| `pr_facts.py:125` | `touches`: migration (`backend/drizzle/`, `schema.ts`), deploy do worker (`backend/`, `worker/`, `infra/`), vault |
| `pr_facts.py:144` | `needs_request`: sem revisão concluída, em curso nem pedido manual depois do head; após push recente, `true` não basta para pedir — espere a automação iniciar |
| `tests/python/test_pr_facts.py` | testes com as respostas reais do `gh` da PR #7 gravadas em `tests/python/fixtures/gh_pr7.json` |
| `skills/merge-pr/evals/` | 3 evals: `pergunta-pr-atrasada-sem-kody` (pergunta não mergeia), `retro-pr-151-threads-kody` (check verde com 7 threads abertas), `rodada-correcao-threads-kody` (uma rodada só: rebase e correções num commit/push; espera review automático incremental) |

## Fluxos
Fatos → 2.1 a 2.2 → espera a revisão automática no head em paralelo com CI; `@kody start-review` só se a automática não começar ou for pulada → threads abertas: para e mostra; o usuário corrige ou aceita → um push dispara o review incremental → 2.5 → resumo → merge travado no head → pós-merge (vault sujo do checkout principal preservado, `pull`, worktree, branch) → histórico no vault → resumo final.

## Invariantes e cuidados
- Depois de qualquer push o head muda e tudo o que foi conferido antes deixa de valer: relê os fatos.
- O Kody é BYOK, pago por chamada: `kodus-config.yml` ativa revisão automática (`automatedReviewActive: true`, `reviewCadence.type: automatic`) a cada push; o dono aceitou esse custo. `@kody start-review` é fallback se a revisão não começar ou for pulada. Cada push de correção também custa uma revisão; reúna as threads num push. Nunca `@kody review --force` sem autorização; não peça de novo enquanto há revisão a caminho.
- Check verde do Kody não é "sem problemas": as threads em aberto bloqueiam até o usuário decidir.
- O repo não tem branch protection: o GitHub mostra `CLEAN` com a branch atrás.
- `pr_facts.py` só lê; o único efeito é o `git fetch`.
- A conferência do vault roda no tree de `head_sha`: `commits` verifica notas existentes e `index --base origin/<base>` bloqueia arquivo novo sem nota, as duas com `timeout 300`. A linha final `commits_status=N index_status=N` é parte da saída esperada; saída não reconhecida é conferência que não rodou: bloqueia o merge e vai para o usuário, sem rodada de correção. Exceção em `ignore_index_paths` só pelo caminho exato, com autorização do usuário.
- Scripts chamados por `<base da skill>/scripts/`, nunca por caminho fixo (learning do trail "As skills do plugin chamam seus scripts por marcador de caminho").

## Relacionados
- [[Monitor do Kody]] · [[Skill create-pr]] · [[Templates Python Go Ruby Kody e pre-push]] (o `kodus-config.yml` modelo)
