---
type: project
created: 2026-12-11
updated: 2026-12-13
status: active
project: "quality-guard"
module: "plugin-instalacao"
verified_against: "aa16785"
covers:
  - "README.md"
  - "AGENTS.md"
  - "CLAUDE.md"
  - ".claude-plugin/*"
  - "scripts/install-antigravity.sh"
  - "tests/python/test_install_antigravity.py"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/plugin-instalacao
---

# Plugin e instalação

## Objetivo
Como o repo se entrega: um plugin do Claude Code com as três skills ([[Skill quality-guard]], [[Skill create-pr]], [[Skill merge-pr]]) e o [[Hook de commit]], instalado pelo marketplace local do clone, e as mesmas skills ligadas ao Antigravity por links simbólicos. O `README.md` é a porta de entrada para quem adota os templates.

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `.claude-plugin/plugin.json` | manifesto: nome `quality-guard`, versão `0.1.0`, descrição das três skills e do hook |
| `.claude-plugin/marketplace.json` | marketplace local `quality-guard-local`, para `claude plugin install quality-guard@quality-guard-local` a partir do clone |
| `README.md` | princípio, estrutura do repo, instalação por máquina (Claude Code e Antigravity), adoção por stack, testes do próprio template e o Second Brain local: MCP `vault` servido por `bin/vault-router` e leitor humano `bin/vault-viewer` |
| `AGENTS.md` | instruções dos agentes neste repo: só o bloco do plugin obsidian-full-sb, gerado por `preflight.py agents-block --write` |
| `CLAUDE.md` | importa `@AGENTS.md` |
| `scripts/install-antigravity.sh` | liga `quality-guard`, `create-pr` e `merge-pr` em `~/.gemini/config/skills/<skill>` apontando para `skills/` deste clone; `--check` só confere (sai 1 se falta), `--uninstall` remove só os links deste clone; `AGY_SKILLS_DIR` troca o destino nos testes |
| `tests/python/test_install_antigravity.py` | testes do script de instalação |

## Fluxos
Máquina nova → clona em `~/Documents/github/quality-guard` → `claude plugin marketplace add "$QG"` e `claude plugin install quality-guard@quality-guard-local` → no Antigravity, `scripts/install-antigravity.sh`. Um `git pull` no clone atualiza as duas instalações, porque o Antigravity lê pelos links.

## Invariantes e cuidados
- O script nunca sobrescreve uma pasta de verdade com o nome de uma skill (cópia manual): avisa e sai 1; a decisão de apagar é do usuário.
- Falha de escrita e skill ausente no clone saem 1, não passam por sucesso.
- O hook de commit é do Claude Code e não vai para o Antigravity; lá valem o `AGENTS.md` e o CI. Learning do trail "O Antigravity recebe as skills do plugin por links para o clone…".
- O Codex ainda não tem instalação (to-do QGT-007, citado no `README.md`).
- Há um clone só do repo; as worktrees saem dele.

## Relacionados
- [[Skill quality-guard]] · [[Skill create-pr]] · [[Skill merge-pr]] · [[Hook de commit]] · [[Gate e CI do repo]]
