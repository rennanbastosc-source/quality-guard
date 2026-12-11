---
type: project
created: 2026-12-11
updated: 2026-12-11
status: active
project: "quality-guard"
module: "quality-guard"
verified_against: "256ad24"
covers:
  - "skills/quality-guard/SKILL.md"
  - "skills/quality-guard/evals/**"
drift_ignore:
  - "LEGACY_COMPLEXITY_MAX"   # nome do sales-agent, citado de propósito
tags:
  - project
  - quality-guard
  - modulo
  - modulo/quality-guard
---

# Skill quality-guard

## Objetivo
Checklist que o agente segue antes de commitar código nos projetos atendidos (sales-agent e agentshop-cowork-discord): testes que provam alguma coisa, complexidade ciclomática ≤ 15 e o entrypoint de verificação rodado uma vez. O CI é o portão de merge; a skill existe para o código chegar verde na primeira tentativa e com testes de verdade (`skills/quality-guard/SKILL.md:15`). Não gera recibo nem duplica o CI.

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `skills/quality-guard/SKILL.md:23` | tabela "Projetos": entrypoint, CI, framework de teste, o que é proibido mockar e a régua de complexidade de cada repo |
| `skills/quality-guard/SKILL.md:40` | seção 1, classificar o diff (só docs, config, infra ou código de produto) |
| `skills/quality-guard/SKILL.md:53` | seção 2, testes: bordas, exceções, ramos, asserção forte e isolamento (banco real, mock só na fronteira) |
| `skills/quality-guard/SKILL.md:88` | seção 3, complexidade ≤ 15 e o ratchet de `LEGACY_COMPLEXITY_MAX` |
| `skills/quality-guard/SKILL.md:96` | seção 4, verificação: check estreito iterando, entrypoint uma vez antes do commit, no máximo 3 rodadas |
| `skills/quality-guard/SKILL.md:117` | como reagir ao lembrete do hook de commit |
| `skills/quality-guard/evals/cupom-sem-teste-de-borda/` | eval: diff de cupom sem teste de borda, esperado apontar os casos e rodar o `quality` antes do commit |
| `skills/quality-guard/evals/diff-so-vault-pula-suite/` | eval: diff só de vault, esperado não rodar a suíte e apontar o anti-drift |

## Fluxos
Diff pronto → classificar (seção 1) → se toca código de produto, checklist de testes e complexidade (seções 2 e 3) → entrypoint uma vez (`npx pnpm@9.15.4 quality` no sales-agent, `./scripts/quality.sh` no agentshop e neste repo) → commit. Se o hook recusar o commit com "🧪 quality-guard" e a skill já rodou para o mesmo conteúdo, basta repetir o commit.

## Invariantes e cuidados
- O texto da skill está escrito para o sales-agent; outros repos traduzem pela tabela "Projetos". Repo novo atendido entra nessa tabela.
- Nunca enfraquecer asserção, apagar teste ou baixar threshold para ficar verde (`SKILL.md`, seção 2).
- A `create-pr` roda o mesmo entrypoint: a seção 4 manda reaproveitar o resultado se a árvore não mudou.
- O lembrete do hook cita os entrypoints por projeto: mudou um entrypoint aqui, mude também a mensagem em [[Hook de commit]].

## Relacionados
- [[Hook de commit]], que dispara o lembrete desta skill.
- [[Skill create-pr]], que roda o mesmo entrypoint.
- [[Templates JS-TS]] e [[Templates Python Go Ruby Kody e pre-push]], as regras que o CI cobra nos projetos.
