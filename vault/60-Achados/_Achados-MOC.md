---
type: moc
created: 2026-12-08
updated: 2026-12-08
status: evergreen
tags:
  - moc
  - achado
---

# 🔎 Achados — MOC

Nó separado do conhecimento geral: só achados de auditoria esperando decisão. Mantido pela skill `obsidian-full-sb:vault-achados`. Próximo ID livre: **QG-004**.

Status: `aberto` → `em-decisao` → `issue` → `em-correcao` → `corrigido` | `descartado`.

## quality-guard

| ID | Módulo | Resumo | Status | Verif. |
|---|---|---|---|---|
| [[60-Achados/quality-guard/QG-001 - diff-coverage do template da falso verde com diff.mnemonicPrefix\|QG-001]] | templates-js-ts | `check-diff-coverage.mjs` do template não acha arquivo nenhum com `diff.mnemonicPrefix=true` e passa sem conferir; o sales-agent já corrigiu | aberto | orquestrador |
| [[60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel\|QG-002]] | hook-commit | `commit_reminder.py` ignora `cd $VAR;` e avalia o repo do cwd, recusando commit de outro repo; em correção na branch `feat/qgt-005` (QGT-005) | em-correcao | orquestrador |
| [[60-Achados/quality-guard/QG-003 - README e skills locais citam caminhos e nomes que nao existem mais\|QG-003]] | docs | README manda clonar em `~/.agents/skills/quality-guard`, que hoje é outra skill sem `templates/`; skill aponta para um segundo clone (`~/Documents/quality-guard`) e eval cita o plugin pelo nome antigo | aberto | orquestrador |
