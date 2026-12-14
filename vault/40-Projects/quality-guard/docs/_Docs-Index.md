---
type: moc
created: 2026-12-08
updated: 2026-12-13
status: evergreen
project: "quality-guard"
indexed_against: "6d1bfdf"
tags:
  - moc
  - quality-guard
  - doc
---

# 📚 quality-guard — Documentação

A documentação do repo mora no vault, uma nota por módulo em `40-Projects/quality-guard/modulos/`, cada uma com os arquivos que cobre (`covers`) e o commit em que foi conferida (`verified_against`). O `README.md` continua sendo a porta de entrada de quem adota os templates. Mantido pelas skills `obsidian-full-sb:vault-indexacao` e `obsidian-full-sb:vault-docs`.

## Módulos

- [[40-Projects/quality-guard/modulos/Skill quality-guard|Skill quality-guard]]: checklist de testes, complexidade e entrypoint antes do commit.
- [[40-Projects/quality-guard/modulos/Hook de commit|Hook de commit]]: `commit_reminder.py`, o lembrete da quality-guard antes de um commit de código.
- [[40-Projects/quality-guard/modulos/Skill create-pr|Skill create-pr]]: abre ou atualiza a PR com as checagens do repo.
- [[40-Projects/quality-guard/modulos/Skill merge-pr|Skill merge-pr]]: pipeline de conferências e merge; `pr_facts.py`.
- [[40-Projects/quality-guard/modulos/Monitor do Kody|Monitor do Kody]]: `kody_progress.py`, progresso da revisão na statusline.
- [[40-Projects/quality-guard/modulos/Templates JS-TS|Templates JS-TS]]: regras ESLint, gate de diff coverage e o workflow reutilizável `quality.yml`.
- [[40-Projects/quality-guard/modulos/Templates Python Go Ruby Kody e pre-push|Templates Python, Go, Ruby, Kody e pre-push]]: modelos das outras stacks, `kodus-config.yml` e o hook `pre-push`.
- [[40-Projects/quality-guard/modulos/Gate e CI do repo|Gate e CI do repo]]: `scripts/quality.sh` e o CI do próprio repo.
- [[40-Projects/quality-guard/modulos/Plugin e instalacao|Plugin e instalação]]: manifesto do plugin, README e instalação no Antigravity.
- [[40-Projects/quality-guard/modulos/Trail no modo team|Trail no modo team]]: `.trail/hook.cjs`, o `SessionStart` que entrega os learnings versionados com ou sem o trail instalado.

## Fora dos módulos

- `LICENSE`: texto da licença, sem comportamento a descrever.
