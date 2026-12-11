---
type: achado
id: QG-002
created: 2026-12-08
updated: 2026-12-10
project: "quality-guard"
module: "hook-commit"
severity: P2
category: teste
status: corrigido
verified: orquestrador
base_commit: "a93e9f8"
evidence:
  - "~/.agents/skills/quality-guard/scripts/commit_reminder.py:43"
  - "~/.agents/skills/quality-guard/scripts/commit_reminder.py:53"
  - "~/.agents/skills/quality-guard/scripts/commit_reminder.py:68"
issue: ""
pr: "https://github.com/rennanbastosc-source/quality-guard/pull/8"
tags:
  - achado
  - quality-guard
  - achado/P2
  - modulo/hook-commit
---

# QG-002 — hook `commit_reminder` confere o repo errado com `cd` por variável

## Problema
O hook `PreToolUse` da quality-guard decide em que repo o `git commit` roda por regex sobre o texto do comando. Quando o comando entra no diretório com `cd $VAR;` (separador `;`, não `&&`), a regex não casa, o hook cai no cwd da sessão e avalia os arquivos desse outro repo. Resultado: recusa (`permissionDecision: deny`) um commit que não leva código nenhum, citando um arquivo de outro repo.

Regra: o próprio script diz que o lembrete vale para "um `git commit` que leva código" (docstring do `commit_reminder.py`). Impacto: ruído e uma tentativa a mais por comando; não deixa commit passar sem lembrete. O caso inverso (deixar passar um commit de código de outro repo sem lembrete) é hipótese não testada.

## Como aconteceu
Em 2026-12-08, nesta sessão, rodei um comando que criava um repo temporário para observar o prefixo do `git diff` (investigação do [[60-Achados/quality-guard/QG-001 - diff-coverage do template da falso verde com diff.mnemonicPrefix|QG-001]]). O hook recusou com: "🧪 quality-guard: este commit leva 1 arquivo(s) de código (.obsidian-vault.toml)". O `.obsidian-vault.toml` é um arquivo não rastreado da raiz do quality-guard (o cwd da sessão), não do repo temporário.

Reprodução isolada (**executada**, com `HOME` temporário para não mexer em `~/.cache/quality-guard/reminded.json`), chamando o script com o JSON do hook e `cwd` = raiz do quality-guard:

```text
'T=$(mktemp -d); cd $T; git init -q; git add f.js; git commit -m i' -> 🧪 quality-guard: este commit leva 1 arquivo(s) de código (.obsidian-vault.toml). ...
'cd /tmp && git commit -m x' -> (silêncio)
```

Esperado: avaliar o repo de `$T` (que não tem código preparado) ou, se o alvo não for resolvível, não recusar com arquivos de outro repo.

## Contexto
- `target_dir` (`commit_reminder.py:43-58`) reconhece só `git -C <dir>` e `cd <dir> &&` (regex na linha 53). Variável atribuída no comando é expandida por `expand`, mas `$(...)` não é resolvível sem executar o shell, e a regex exige `&&`.
- Sem alvo reconhecido, a linha 58 devolve o cwd.
- `commit_scope` (linha 68): com `git add` no mesmo comando, soma os não rastreados do repo avaliado; é por isso que um arquivo não rastreado do cwd entrou na lista.
- O hook está registrado em `~/.claude/settings.json` (`PreToolUse`, matcher `Bash`) com caminho fixo para `~/.agents/skills/quality-guard/scripts/commit_reminder.py`. A skill não tem git: este arquivo não tem histórico. A migração para o plugin quality-guard vai mover o hook para `hooks/` do repo, e é lá que a correção deve cair.
- Restrição: o hook não pode derrubar o turno (exceção libera, `main` no fim do arquivo) e deve continuar 0 ms fora de `git commit`.

## Onde procurar
- `~/.agents/skills/quality-guard/scripts/commit_reminder.py:43-58` — `target_dir`, onde o alvo é decidido.
- `~/.agents/skills/quality-guard/scripts/commit_reminder.py:61-76` — `commit_scope`, aproximação com `git add`.
- `~/.agents/skills/quality-guard/scripts/commit_reminder.py:94` — classificação código × doc (`DOC_RE`, linha 29): `.toml` conta como código.
- Testes: não existem para este script.

## Como testar
- Reproduzir (**executado**): alimente o script com `{"tool_input":{"command":"T=$(mktemp -d); cd $T; git init -q; git add f.js; git commit -m i"},"cwd":"<repo com arquivo de código não rastreado>"}` no stdin, com `HOME` temporário, e veja `permissionDecision: deny` citando arquivo do cwd.
- Teste a criar (no plugin, ex. `tests/test_commit_reminder.py`, pytest): casos `cd $X; git commit`, `cd dir; git commit`, `cd dir && git commit`, `git -C dir commit`, `(cd dir && git commit)`; para cada um, afirmar qual repo foi avaliado ou que o hook ficou calado quando o alvo não é resolvível.

## Como validar que foi resolvido
- [x] Os dois comandos da reprodução dão o resultado esperado (`tests/python/test_commit_reminder.py`: "test_reproducao_do_qg002_mktemp_fica_calado" e "test_avalia_o_repo_para_onde_o_comando_vai", na branch `feat/qgt-005`).
- [x] `cd dir && git commit` e `git -C dir commit` continuam lembrando no repo certo (não regressão; mesmo teste parametrizado).
- [x] Testes novos rodam no gate do repo do plugin (`./scripts/quality.sh`, chamado no CI).

## Lacunas
- ~~Se o hook deixa passar sem lembrete um commit de código quando o cwd é um repo sem código preparado e o alvo real tem código.~~ Fechada em 2026-12-10: com a correção ele lembra no alvo ("test_alvo_com_codigo_lembra_mesmo_com_cwd_sem_codigo").
- Se `.obsidian-vault.toml` (e arquivos de config de vault em geral) deveria contar como doc no `DOC_RE`. É escolha de design; ver Opções.

## Opções de correção
- A: alvo não resolvível (variável vinda de `$(...)`, `cd` sem `&&`) → hook fica calado. Custo: alguns commits de código não recebem o lembrete; o CI continua sendo o portão.
- B: aceitar também `cd <dir>;` e `cd <dir>\n` e, com alvo não resolvível, lembrar sem listar arquivos (texto genérico). Custo: regex maior.
- C: ler o diretório real do processo no hook `PostToolUse`... não serve, o lembrete precisa vir antes do commit. Descartada salvo outra ideia.

## Histórico
- 2026-12-08: registrado (Claude Code, na investigação das skills para o plugin quality-guard).
- 2026-12-10: em correção na branch `feat/qgt-005` (QGT-005), commit `1dcd3ef`, com a opção A: o hook aplica os `cd` antes do commit em ordem (`&&`, `;`, quebra de linha, `( … )`), lê o `-C` só da própria chamada do `git commit` e fica calado quando o alvo só seria conhecido executando o shell. O código agora mora em `skills/quality-guard/scripts/commit_reminder.py` do plugin (`target_dir`, `resolve`). Conferido: os 12 testes do QG-002 falham com o script da `main` e passam com o novo; `./scripts/quality.sh` verde (100 testes Python, 100% de linhas e branches). Passa a `corrigido` quando a PR for mergeada.
- 2026-12-10: corrigido, com a PR #8 mergeada na `main` (merge `b0c1783`, 10:50 BRT). Critérios de "Como validar" conferidos pelo gate do head mergeado `7657f40` (`./scripts/quality.sh`: 124 testes Python, 100% de linhas e branches) e pelo CI em Ubuntu e Windows. Na revisão do Kody, o hook passou também a reconhecer `cd` seguido de `||`, `|` ou redirecionamento, e a ignorar `cd` em subshell fechado antes do commit, dentro de aspas, escapado ou em comentário. Um caso que ficou para depois, o `#` no meio de uma palavra, está no [[60-Achados/quality-guard/QG-004 - hook commit_reminder trata hash no meio de palavra como comentario|QG-004]].
