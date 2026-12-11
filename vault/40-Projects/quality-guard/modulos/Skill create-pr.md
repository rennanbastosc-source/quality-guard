---
type: project
created: 2026-12-11
updated: 2026-12-11
status: active
project: "quality-guard"
module: "create-pr"
verified_against: "256ad24"
covers:
  - "skills/create-pr/**"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/create-pr
---

# Skill create-pr

## Objetivo
Abre ou atualiza o Pull Request da branch atual com as checagens do repo e um corpo que o revisor entende sem perguntar nada. O pedido do usuário ("abre o PR") é a autorização para preparar a branch, commitar, rebasear branch não publicada, dar push normal e abrir/atualizar o PR, e só para isso (`skills/create-pr/SKILL.md:18`). Não faz merge: isso é da [[Skill merge-pr]].

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `skills/create-pr/SKILL.md:18` | autorização: o que o pedido cobre e o que exige autorização à parte (force-push, `reset`, merge, migration) |
| `skills/create-pr/SKILL.md:37` | tabela "Projetos": como cada seção se traduz no agentshop-cowork-discord |
| `skills/create-pr/SKILL.md:60` | seção 0, onde estou: branch, PR existente, worktree; nunca abrir PR da `main` |
| `skills/create-pr/SKILL.md:81` | seção 1, commit em conventional commit PT-BR e rebase em `origin/main` antes das checagens |
| `skills/create-pr/SKILL.md:96` | seção 2, checagens que bloqueiam: [[Skill quality-guard]] e entrypoint, migration, contrato API ↔ dashboard, anti-drift do vault, achados fora do escopo |
| `skills/create-pr/SKILL.md:200` | seção 3, contexto para o corpo |
| `skills/create-pr/SKILL.md:235` | seção 4, push e PR: corpo em arquivo novo no scratchpad, `--body-file`, labels só existentes, template do corpo |
| `skills/create-pr/SKILL.md:334` | atualizar o corpo de um PR sem apagar blocos de bot |
| `skills/create-pr/SKILL.md:359` | resumo final ao usuário |
| `skills/create-pr/evals/<caso>/` | 3 evals (`case.yaml`, `prompt.md`, `graders/`, `files/fixture.md`, `place-files.sh` que copia `files/` para o diretório do caso) |

Evals: `fix-fsm-migration-atualiza-pr` (atualiza PR existente, preserva bloco de bot, avisa migration), `rota-cupom-com-issue` (`Refs` em vez de `Closes` quando um critério não tem prova), `tela-dashboard-com-lacunas` (declara o que não foi feito, sem marcador de rascunho).

## Fluxos
Onde estou → commit → rebase → checagens (falhou: corrige ou para) → contexto → corpo num arquivo novo → `git push -u origin HEAD` → `gh pr create` (ou `gh pr edit --body-file` se o PR existe) → confere com `gh pr view` → resumo.

## Invariantes e cuidados
- Rebase **antes** das checagens, para elas rodarem sobre o que entra na `main`.
- Corpo sempre por `--body-file` com nome único (branch e hora): crase, aspas e `$` quebram o `--body`, e um nome fixo colide com outra sessão.
- Não abrir PR vermelho "para o CI ver", não afrouxar asserção nem baixar threshold.
- O texto descreve o sales-agent; outro repo se traduz pela tabela "Projetos". Repo novo atendido entra ali e na mesma tabela da [[Skill merge-pr]] e da [[Skill quality-guard]].

## Relacionados
- [[Skill quality-guard]] · [[Skill merge-pr]] · [[Gate e CI do repo]]
