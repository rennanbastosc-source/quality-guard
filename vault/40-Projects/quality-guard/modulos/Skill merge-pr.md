---
type: project
created: 2026-12-11
updated: 2026-12-11
status: active
project: "quality-guard"
module: "merge-pr"
verified_against: "256ad24"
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
| `skills/merge-pr/SKILL.md:22` | autorização: o pedido de merge cobre o merge condicionado ao pipeline, o `@kody start-review` e a higienização; commit, push, rebase, `--admin` e `--force` exigem autorização à parte |
| `skills/merge-pr/SKILL.md:39` | passo 1, fatos da PR pelo `pr_facts.py` (relidos a cada volta do pipeline) |
| `skills/merge-pr/SKILL.md:53` | tabela "Projetos": CI, Kody, migration/deploy e vault de cada repo atendido |
| `skills/merge-pr/SKILL.md:68` | 2.1 estado e destino; `:79` 2.2 base atualizada (confia no `behind`, não no `merge_state`); `:95` 2.3 CI |
| `skills/merge-pr/SKILL.md:109` | 2.4 Kody: pedir uma revisão por rodada, em paralelo com o CI, acompanhar com o [[Monitor do Kody]], tratar as threads; `:175` rodada de correção |
| `skills/merge-pr/SKILL.md:191` | 2.5 conteúdo e deploy: migration antes do merge, `deploy-worker`, anti-drift com `drift_check.py commits` numa worktree no head |
| `skills/merge-pr/SKILL.md:228` | 4, merge com `gh pr merge --merge --match-head-commit`; `:238` 5, pós-merge; `:264` histórico de merges no vault |
| `skills/merge-pr/scripts/pr_facts.py:43` | `main`: coleta só lendo e imprime JSON (`pr`, `default_branch`, `base_check`, `checks`, `kody`, `touches`) |
| `pr_facts.py:62` | `behind` pela API `compare` do GitHub (sem checkout local) |
| `pr_facts.py:87` | threads de revisão por GraphQL, com severidade tirada do badge (`SEVERITY_RE`) e `on_head` |
| `pr_facts.py:105` | comentários paginados: resumos do Kody e pedidos `@kody start-review`/`review` com `after_head` |
| `pr_facts.py:125` | `touches`: migration (`backend/drizzle/`, `schema.ts`), deploy do worker (`backend/`, `worker/`, `infra/`), vault |
| `pr_facts.py:144` | `needs_request`: sem revisão concluída, em curso nem pedida depois do head |
| `tests/python/test_pr_facts.py` | testes com as respostas reais do `gh` da PR #7 gravadas em `tests/python/fixtures/gh_pr7.json` |
| `skills/merge-pr/evals/` | 3 evals: `pergunta-pr-atrasada-sem-kody` (pergunta não mergeia), `retro-pr-151-threads-kody` (check verde com 7 threads abertas), `rodada-correcao-threads-kody` (uma rodada só: rebase e correção num commit e num pedido) |

## Fluxos
Fatos → 2.1 a 2.2 → pede o Kody já (se `needs_request`) e espera CI e Kody juntos → threads abertas: para e mostra; o usuário corrige ou aceita → 2.5 → resumo → merge travado no head → pós-merge (vault sujo do checkout principal preservado, `pull`, worktree, branch) → histórico no vault → resumo final.

## Invariantes e cuidados
- Depois de qualquer push o head muda e tudo o que foi conferido antes deixa de valer: relê os fatos.
- O Kody é BYOK, pago por chamada, e só roda quando pedido (`kodus-config.yml` desliga a revisão por push). Nunca `@kody review --force` sem autorização; não pedir de novo enquanto há revisão a caminho.
- Check verde do Kody não é "sem problemas": as threads em aberto bloqueiam até o usuário decidir.
- O repo não tem branch protection: o GitHub mostra `CLEAN` com a branch atrás.
- `pr_facts.py` só lê; o único efeito é o `git fetch`.
- Scripts chamados por `<base da skill>/scripts/`, nunca por caminho fixo (learning do trail "As skills do plugin chamam seus scripts por marcador de caminho").

## Relacionados
- [[Monitor do Kody]] · [[Skill create-pr]] · [[Templates Python Go Ruby Kody e pre-push]] (o `kodus-config.yml` modelo)
