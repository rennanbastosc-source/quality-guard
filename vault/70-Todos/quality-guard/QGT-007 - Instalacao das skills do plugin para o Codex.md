---
type: todo
id: QGT-007
created: 2026-12-10
updated: 2026-12-10
project: "quality-guard"
status: aberto
priority: baixa
due: ""
origin: "[[70-Todos/quality-guard/QGT-006 - Instalacao nativa das skills para Antigravity e Codex|QGT-006]], decisão do usuário em 2026-12-10"
tags:
  - todo
  - quality-guard
---

# QGT-007 — Instalação das skills do plugin para o Codex

## O quê
Quando o Codex for instalado nesta máquina, ligar as três skills do plugin (`quality-guard`, `create-pr`, `merge-pr`) ao Codex a partir de `skills/` do clone, no mesmo molde do `scripts/install-antigravity.sh` (links para o clone, sem cópia), conferindo antes em que pasta o Codex instalado procura skills globais.

## Por quê
O usuário tirou o Codex do escopo do QGT-006 em 2026-12-10 porque ele não está instalado: não há binário `codex` no PATH, só `~/.codex` com `config.toml` e `hooks.json` do ai-memory. Sem o Codex não dá para conferir se as skills aparecem numa sessão dele.

## Como saber que terminou
- Numa sessão nova do Codex as três skills aparecem e os scripts delas rodam a partir do clone.
- O README descreve o passo para o Codex.

## Histórico
- 2026-12-10: criado a partir do QGT-006.
