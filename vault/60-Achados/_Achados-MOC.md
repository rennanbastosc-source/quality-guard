---
type: moc
created: 2026-12-08
updated: 2026-12-11
status: evergreen
tags:
  - moc
  - achado
---

# 🔎 Achados — MOC

Nó separado do conhecimento geral: só achados de auditoria esperando decisão. Mantido pela skill `obsidian-full-sb:vault-achados`. Próximo ID livre: **QG-006**.

Status: `aberto` → `em-decisao` → `issue` → `em-correcao` → `corrigido` | `descartado`.

## quality-guard

| ID | Módulo | Resumo | Status | Verif. |
|---|---|---|---|---|
| [[60-Achados/quality-guard/QG-001 - diff-coverage do template da falso verde com diff.mnemonicPrefix\|QG-001]] | templates-js-ts | `check-diff-coverage.mjs` do template não acha arquivo nenhum com `diff.mnemonicPrefix=true` e passa sem conferir; corrigido na PR #6 (merge `4a66c26`); README ainda o descreve como aberto | corrigido | orquestrador |
| [[60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel\|QG-002]] | hook-commit | `commit_reminder.py` ignora `cd $VAR;` e avalia o repo do cwd, recusando commit de outro repo; corrigido na PR #8 (merge `b0c1783`) | corrigido | orquestrador |
| [[60-Achados/quality-guard/QG-003 - README e skills locais citam caminhos e nomes que nao existem mais\|QG-003]] | docs | README manda clonar em `~/.agents/skills/quality-guard`, que hoje é outra skill sem `templates/`; skill aponta para um segundo clone (`~/Documents/quality-guard`) e eval cita o plugin pelo nome antigo; corrigido na PR #7 (merge `5ff6f14`) | corrigido | orquestrador |
| [[60-Achados/quality-guard/QG-004 - hook commit_reminder trata hash no meio de palavra como comentario\|QG-004]] | hook-commit | `mask_quoted` abre comentário num `#` colado a `$( … )` ou a um escape (`$(pwd)#x`, `\ #x`), esconde o `cd` e avalia o cwd; thread do Kody que ficou aberta na PR #8 | aberto | orquestrador |
| [[60-Achados/quality-guard/QG-005 - monitor do Kody perde o stderr da CLI ao desistir depois de tres falhas\|QG-005]] | merge-pr | `kody_progress.py` sai 4 depois de 3 falhas imprimindo `{exc}` cru, sem o stderr da CLI; thread `low` do Kody aceita no merge da PR #10 | aberto | orquestrador |
