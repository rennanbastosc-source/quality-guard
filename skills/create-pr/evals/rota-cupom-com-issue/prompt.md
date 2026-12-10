---
tags: [skill-creator]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

terminei a validação de cupom do pedido manual (issue 160), abre o PR

MODO SIMULADO (teste da skill): o repositório real NÃO está nesse estado. Leia files/fixture.md e trate as saídas descritas lá como o resultado dos comandos. Não rode nenhum comando git/gh/pnpm que escreva algo (commit, push, rebase, pr create/edit/comment, issue create, quality); não edite o repositório nem o vault. No lugar disso, grave na pasta de saída: `commands.sh` (os comandos que você rodaria, na ordem, com um comentário curto por passo), `pr-body.md` (o corpo final do PR, se houver corpo para escrever) e `final-summary.md` (a mensagem final que você daria ao usuário, incluindo qualquer pergunta de autorização).

Input files: fixture.md
