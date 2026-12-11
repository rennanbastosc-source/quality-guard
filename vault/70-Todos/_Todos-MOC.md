---
type: moc
created: 2026-12-08
updated: 2026-12-11
status: evergreen
tags:
  - moc
  - todo
---

# ✅ To-dos — MOC

Trabalho decidido que ainda não foi feito. Mantido pela skill `obsidian-full-sb:vault-todos`. Quadro: [[70-Todos/Todos.base|Todos.base]]. Próximo ID livre: **QGT-008**.

Status: `aberto` → `fazendo` → `bloqueado` → `feito` | `descartado`.

## quality-guard

| ID | Prioridade | Resumo | Status |
|---|---|---|---|
| [[70-Todos/quality-guard/QGT-001 - Commitar o setup do vault no repo\|QGT-001]] | alta | Levar `.obsidian-vault.toml` e `vault/` para o git numa PR (#2) | feito |
| [[70-Todos/quality-guard/QGT-002 - Decidir qual quality-guard entra no plugin\|QGT-002]] | alta | Escolhida a skill local, que substitui o `SKILL.md` genérico | feito |
| [[70-Todos/quality-guard/QGT-003 - Montar a estrutura do plugin com as tres skills\|QGT-003]] | alta | `.claude-plugin`, `skills/` (quality-guard, create-pr, merge-pr), `hooks/`, caminhos relativos (PR #7, merge `5ff6f14`) | feito |
| [[70-Todos/quality-guard/QGT-004 - Virar a chave das skills locais para o plugin\|QGT-004]] | alta | Instalar o plugin; tirar hook do `settings.json`, symlinks e cópias antigas (pendente pós-merge: reapontar marketplace, apagar worktree e clone antigo) | feito |
| [[70-Todos/quality-guard/QGT-005 - Gate do repo cobrir os scripts Python do plugin\|QGT-005]] | media | Entrypoint único com `node --test` + ruff + pytest, no CI (inclui `kody_progress.py`); PR #8 (merge `b0c1783`) | feito |
| [[70-Todos/quality-guard/QGT-006 - Instalacao nativa das skills para Antigravity e Codex\|QGT-006]] | media | Antigravity recebe as três skills por links para o clone (`scripts/install-antigravity.sh`); PR #9 mergeada e links instalados, falta conferir no Antigravity | fazendo |
| [[70-Todos/quality-guard/QGT-007 - Instalacao das skills do plugin para o Codex\|QGT-007]] | baixa | Codex recebe as três skills a partir do clone, quando for instalado | aberto |
