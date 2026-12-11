---
type: achado
id: QG-003
created: 2026-12-08
updated: 2026-12-10
project: "quality-guard"
module: "docs"
severity: P2
category: drift
status: corrigido
verified: orquestrador
base_commit: "a93e9f8"
evidence:
  - "README.md:35"
  - "README.md:47"
  - "~/.agents/skills/quality-guard/SKILL.md:132"
  - "~/.agents/skills/quality-guard/evals/diff-so-vault-pula-suite/case.yaml:4"
issue: ""
pr: "https://github.com/rennanbastosc-source/quality-guard/pull/7"
tags:
  - achado
  - quality-guard
  - achado/P2
  - modulo/docs
---

# QG-003 — README e skills locais citam caminhos e nomes que não existem mais

## Problema
O README e as cópias locais das skills descrevem uma instalação que não é a desta máquina. Quem seguir o README não acha os templates no caminho indicado, e a quality-guard local aponta para um caminho do template que não existe.

Impacto concreto: o passo "Hook `pre-push`" do README (`cp ~/.agents/skills/quality-guard/templates/hooks/pre-push ...`) falha nesta máquina, porque `~/.agents/skills/quality-guard` é a skill local (sem `templates/`), não um clone do repo.

## Como aconteceu
Leitura e comandos desta sessão (2026-12-08):

- `README.md:35` e `:38` mandam clonar o repo em `~/.agents/skills/quality-guard`; `README.md:47` copia `templates/hooks/pre-push` de lá.
- `git -C ~/.agents/skills/quality-guard rev-parse --show-toplevel` → `fatal: não é um repositório git`. `ls -la ~/.agents/skills/quality-guard` mostra só `SKILL.md`, `evals/`, `scripts/` (e `__pycache__`), sem `templates/`.
- `README.md:3` e `:13` descrevem a skill como "~45 linhas"; a quality-guard instalada (`~/.agents/skills/quality-guard/SKILL.md`) é outra, específica do sales-agent e do agentshop, com 8087 bytes.
- `~/.agents/skills/quality-guard/SKILL.md:132`: "O template público de onde esta skill saiu está em `~/Documents/quality-guard`". Esse caminho existe, mas há **dois clones** do mesmo repo: `git -C ~/Documents/quality-guard rev-parse HEAD` e `git -C ~/Documents/github/quality-guard rev-parse HEAD` devolvem os dois `a93e9f803435e2787a0ff0643ac9c3491dea82ce`, e `git status --short` no primeiro saiu vazio. O plugin vai nascer em `~/Documents/github/quality-guard` (até 2026-12-08 aninhado em `~/Documents/github/quality-guard/quality-guard`, quando subi o clone um nível); a skill aponta para o outro, e uma edição pode cair no clone errado.
- `~/.agents/skills/quality-guard/evals/diff-so-vault-pula-suite/case.yaml:4` e `graders/03-g.md:7` citam `obsidian-second-brain`; o plugin hoje se chama `obsidian-full-sb` (skill `obsidian-full-sb:vault-docs`, como a própria quality-guard cita na seção 1).

## Contexto
O repo nasceu como template + skill genérica clonada em `~/.agents/skills`. Depois a skill local foi reescrita para os projetos (sales-agent, agentshop) e ganhou o hook de commit, sem voltar para o repo. Em 2026-12-08 decidimos transformar o repo num plugin do Claude Code com `quality-guard`, `create-pr` e `merge-pr`; a correção deste drift faz parte dessa migração e não deve ser feita antes, para não editar duas vezes.

O que precisa continuar valendo: consumidores do workflow reutilizável `quality.yml@v1` e quem copia de `templates/`.

## Onde procurar
- `README.md:3,13,18,35,38,47` — instalação e descrição da skill.
- `SKILL.md` (raiz do repo) — a skill genérica que o README descreve.
- `~/.agents/skills/quality-guard/SKILL.md:132` — caminho do template.
- `~/.agents/skills/quality-guard/evals/diff-so-vault-pula-suite/case.yaml:4`, `graders/03-g.md:7` — nome antigo do plugin.

## Como testar
- **Executado**: `git -C ~/.agents/skills/quality-guard rev-parse --show-toplevel` (falha) e `ls -la ~/.agents/skills/quality-guard` (sem `templates/`).
- Depois da migração: seguir o README do zero num diretório temporário (instalar o plugin, copiar `templates/hooks/pre-push`) e conferir que cada caminho citado existe; `grep -rn "obsidian-second-brain\|Documents/quality-guard" skills/ README.md` sem resultado.

## Como validar que foi resolvido
- [x] Todo caminho citado no README existe depois de seguir a instalação descrita (conferido em 2026-12-08 na branch `docs/readme-estado-atual`).
- [x] A skill e os evals não citam `~/Documents/quality-guard` nem `obsidian-second-brain` (conferido em 2026-12-10 na PR #7, head `75f67d0`).
- [x] O README descreve o plugin e as três skills, não a skill de ~45 linhas (conferido em 2026-12-10 na PR #7, head `75f67d0`).

## Lacunas
- Se algo além da skill usa o clone `~/Documents/quality-guard` (e se ele pode ser apagado). Não procurei. Coletar: `grep -rn "Documents/quality-guard" ~/.claude ~/.agents ~/.gemini 2>/dev/null` e perguntar ao usuário.
- Se outra máquina ou o Antigravity/Codex ainda usam o clone em `~/.agents/skills/quality-guard` como o README descreve. Coletar: perguntar ao usuário.

## Opções de correção
- A: corrigir junto da migração para o plugin (README novo, skills movidas para `skills/`, evals atualizados). Recomendado.
- B: corrigir só os caminhos agora, antes da migração. Custo: editar duas vezes.

## Histórico
- 2026-12-08: registrado (Claude Code, na investigação das skills para o plugin quality-guard).
- 2026-12-08: parte do README tratada na branch `docs/readme-estado-atual`, a pedido do usuário (antecipa a opção A só para o README). A instalação passa a usar `QG=<clone>` em vez de `~/.agents/skills/quality-guard`, as contagens viram ~70 linhas (skill) e 14 linhas (pre-push), e entram as seções de limitação conhecida (QG-001), Second Brain e próximos passos. Conferido: os três caminhos `$QG/...` citados existem (`SKILL.md`, `templates/hooks/pre-push`, `templates/js-ts/scripts/check-diff-coverage.mjs`). Continua aberto: `~/.agents/skills/quality-guard/SKILL.md:132` e os evals com `obsidian-second-brain`, que saem com o QGT-003.
- 2026-12-10: status `em-correcao` (o estado do esquema para correção em PR ainda não mergeada). A correção está na PR #7 (https://github.com/rennanbastosc-source/quality-guard/pull/7, branch `feat/qdg-003`, head `75f67d0`, `state: OPEN`), junto do [[70-Todos/quality-guard/QGT-003 - Montar a estrutura do plugin com as tres skills|QGT-003]]. Conferido nesta sessão na worktree `~/.herdr/worktrees/quality-guard/kodySetup`: `grep -rn "\.agents/skills\|Documents/quality-guard\|obsidian-second-brain" skills/` sem resultado (exit 1); `SKILL.md` da raiz removido; `README.md:3` e `:13` descrevem o plugin do Claude Code com as três skills e o hook. Os dois checkboxes restantes foram marcados. Passa a `corrigido` quando a PR #7 for mergeada. Lacuna sobre o clone `~/Documents/quality-guard`: decidido no [[70-Todos/quality-guard/QGT-004 - Virar a chave das skills locais para o plugin|QGT-004]] mantê-lo até o merge (é o repo da worktree) e apagá-lo depois.
- 2026-12-10: status `corrigido`, por pedido explícito do usuário depois do merge da PR #7. Conferido nesta sessão: `gh pr view 7 --json state,mergeCommit` → `MERGED`, merge commit `5ff6f14072b41b59d762404344db62cc865140a6` (02:57 BRT, registrado em [[10-Daily/2026-12-10|2026-12-10]]). Critérios de "Como validar" reconferidos no merge commit: `git grep -n -e '\.agents/skills' -e 'Documents/quality-guard' -e 'obsidian-second-brain' 5ff6f14 -- skills/` sem resultado (exit 1); `git cat-file -e 5ff6f14:SKILL.md` falha (`SKILL.md` da raiz removido); `README.md:3` no merge commit descreve "a Claude Code plugin with three skills (`quality-guard`, `create-pr`, `merge-pr`) plus a pre-commit reminder hook". As duas lacunas (uso do clone `~/Documents/quality-guard` por outras ferramentas e uso de `~/.agents/skills/quality-guard` em outra máquina ou no Antigravity/Codex) não foram fechadas nesta sessão; a da instalação no Antigravity/Codex segue no QGT-006.
