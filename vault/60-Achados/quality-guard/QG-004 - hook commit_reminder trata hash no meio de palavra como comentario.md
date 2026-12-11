---
type: achado
id: QG-004
created: 2026-12-10
updated: 2026-12-10
project: "quality-guard"
module: "hook-commit"
severity: P2
category: teste
status: aberto
verified: orquestrador
base_commit: "b0c1783"
evidence:
  - "skills/quality-guard/scripts/commit_reminder.py:65"
  - "skills/quality-guard/scripts/commit_reminder.py:93"
issue: ""
pr: ""
tags:
  - achado
  - quality-guard
  - achado/P2
  - modulo/hook-commit
---

# QG-004 — hook `commit_reminder` trata `#` no meio de palavra como comentário

## Problema
Antes de procurar os `cd`, o hook mascara o comando (`mask_quoted`) e trata como comentário, até o fim da linha, um `#` cujo caractere anterior está em `WORD_START`. Isso erra em dois casos em que, para o shell, o `#` está no meio de uma palavra: logo depois do `)` de uma substituição `$( … )` e logo depois de um caractere escapado (por exemplo `\ `). Nesses casos, o resto da linha some da máscara, o `cd` real não casa e o hook avalia o cwd, que é o mesmo sintoma do [[60-Achados/quality-guard/QG-002 - hook commit_reminder confere o repo errado com cd por variavel|QG-002]].

Regra: o hook deve avaliar o repo para onde o comando leva, e ficar calado quando não der para saber (learning `.trail/learnings/2026-12-10-o-hook-de-lembrete-da-quality-rennanbastosc.md` e QG-002). Impacto: no caso testado, o lembrete cita os arquivos do cwd em vez dos do repo-alvo. É raro, porque exige um `#` colado a `$( … )` ou a um escape na mesma linha antes do `cd`.

## Como aconteceu
Na 4ª rodada do Kody na PR #8 (head `7657f40`), em 2026-12-10, ficou aberta a thread "A regra de comentário mascara `#` no meio de um token" em `commit_reminder.py:95`. Por decisão do usuário ("Corrigir e parar aqui": sem quinta rodada), a PR foi mergeada com ela aberta, e o caso virou este achado.

Reprodução **executada** em 2026-12-10, no checkout em `b0c1783`, chamando `target_dir(cmd, '/home')` com um diretório-alvo `T` existente:

```text
'echo $(pwd)#x; cd T; git commit -m x'   -> /home   (esperado: T)
'echo \ #x; cd T; git commit -m x'       -> /home   (esperado: T)
'echo a#b; cd T; git commit -m x'        -> T       (já funciona)
```

E no bash, conferindo que nesses casos o `#` não abre comentário:

```text
$ bash -c 'echo $(echo p)#x; echo depois'
p#x
depois
$ bash -c 'echo \ #x; echo depois'
 #x
depois
```

## Contexto
- `mask_quoted` nasceu nas rodadas do Kody na PR #8: troca por `x`, mantendo o comprimento, o que está entre aspas (`'…'`, `"…"`, `$'…'`), o caractere depois de `\` e os comentários. Depois disso, `CD_RE` e `closed_subshells` rodam sobre a máscara, e o argumento do `cd` é lido do texto original nas mesmas posições.
- A regra do comentário olha só o caractere cru anterior (`prev`), sem saber se ele fecha uma substituição ou se foi escapado.
- Restrições: o hook roda a cada comando Bash, em toda sessão. Ele não pode derrubar o turno e deve ficar barato fora de `git commit`. Quando não souber o alvo, deve ficar calado, e não cair no cwd.
- A decisão de mascarar em vez de tokenizar, com as alternativas descartadas (`shlex`), está no learning da branch `feat/qgt-006` (commit `c844398`).

## Onde procurar
- `skills/quality-guard/scripts/commit_reminder.py:65`: `WORD_START`, o conjunto de caracteres que, como anterior, faz o `#` abrir comentário.
- `skills/quality-guard/scripts/commit_reminder.py:68-99`: `mask_quoted`. A regra do `#` fica na linha 93 (`elif ch == "#" and prev in WORD_START`).
- `skills/quality-guard/scripts/commit_reminder.py:114`: `target_dir`, que usa a máscara.
- `tests/python/test_commit_reminder.py`: `test_avalia_o_repo_para_onde_o_comando_vai` (casos `a#b` e comentário com apóstrofo) e `test_cd_entre_aspas_ou_escapado_nao_e_comando` (casos `# cd …`). É aí que os casos novos entram.

## Como testar
- Reproduzir (**executado**): `python3 -c "import sys; sys.path.insert(0,'skills/quality-guard/scripts'); import commit_reminder as c; print(c.target_dir('echo \$(pwd)#x; cd /tmp; git commit -m x', '/home'))"` imprime `/home`, quando deveria imprimir `/tmp`.
- Teste a criar (**não executado**): acrescentar a `test_avalia_o_repo_para_onde_o_comando_vai` os templates `"echo $(pwd)#x; cd {t}; git commit -m x"` e `"echo \\ #x; cd {t}; git commit -m x"`. Os dois devem citar `alvo.py`. Rodar com `./scripts/quality.sh`.

## Como validar que foi resolvido
- [ ] Os dois templates acima falham com o código de `b0c1783` e passam com a correção.
- [ ] Os casos de comentário que já funcionam continuam iguais: `# cd {t}\ngit commit`, `true # ; cd {t}\ngit commit` e `echo ok # don't\ncd {t} && git commit`.
- [ ] `./scripts/quality.sh` verde, com 100% de linhas e branches.

## Lacunas
- Se há outros contextos em que um `#` depois de um caractere de `WORD_START` não abre comentário no bash. Por exemplo, logo depois de `<` ou `>` (`echo a >#f`) e dentro de `${…}` (`${#var}`, `${x#pre}`). Não testei. Para coletar, rode cada um no `bash -c '…; echo depois'` e no `target_dir`.

## Opções de correção
- A: guardar na máscara se há uma palavra em andamento: o `)` que fecha `$( … )` e o caractere escapado mantêm a palavra aberta, e o `#` só abre comentário com a palavra fechada. Custo: mais estado em `mask_quoted`, que já é a função mais ramificada do hook.
- B: não tratar comentários. Custo: volta o caso do apóstrofo em comentário (`# don't`) escondendo o `cd`, que foi a thread da 3ª rodada.
- C: aceitar como limitação documentada. Custo: o lembrete cita o repo errado nesses comandos raros, sem bloquear nenhum commit além de uma tentativa a mais.

## Histórico
- 2026-12-10: registrado (Claude Code, no merge da PR #8), a partir da thread aberta do Kody, por decisão do usuário de mergear sem uma quinta rodada.
