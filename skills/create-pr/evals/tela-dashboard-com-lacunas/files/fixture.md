# Fixture — estado simulado do repositório (sales-agent / ChatBotRDO)

Tudo abaixo é a saída que os comandos dariam AGORA. Use estes valores no lugar de rodar os comandos.
Comandos que só leem podem ser "rodados" consultando esta fixture. Nada aqui existe no repositório real.
Se uma informação não está aqui, ela não está disponível.

## git branch --show-current
feat/172-filtro-conversas-por-estado

## git status --short
(vazio)

## gh pr view
no pull requests found for branch "feat/172-filtro-conversas-por-estado"

## git log --oneline origin/main..HEAD
7a7a7a7 feat(dashboard): filtro de conversas por estado da FSM na tela Conversas

## git fetch origin && git rebase origin/main
Successfully rebased (branch nunca publicada)

## git diff --stat origin/main...HEAD
 dashboard/src/components/conversations/StateFilter.tsx    | 64 ++++++++++++
 dashboard/src/router.tsx                                  | 18 +++-
 dashboard/src/lib/conversationStates.ts                   | 22 ++++
 dashboard/tests/conversationStates.test.ts                | 41 ++++++++
 4 files changed, 142 insertions(+), 3 deletions(-)

## Resumo da mudança
A tela Conversas ganha um seletor de estado (BROWSING, COLLECTING, CONFIRMING_ORDER, AWAITING_PAYMENT,
HUMAN_HANDOFF, OPTED_OUT). O filtro é aplicado no cliente sobre a lista que `GET /api/t/:slug/conversations`
já devolve (o campo `macroState` já vem na resposta). Nenhuma rota nova ou alterada. O estado escolhido vai
para a query string (`?state=HUMAN_HANDOFF`), então o link pode ser compartilhado.
`conversationStates.ts` normaliza `AGENT_ACTIVE` legado para `BROWSING` antes de filtrar.

## Testes (dashboard/tests/conversationStates.test.ts) — nomes exatos no HEAD
- it("normaliza AGENT_ACTIVE para BROWSING")
- it("filtra a lista pelo estado escolhido")
- it("sem estado na query mostra todas as conversas")
(StateFilter.tsx é componente React: fora do denominador de cobertura; sem teste de componente.)

## gh issue view 172 --json title,body,labels
GraphQL: Could not resolve to an issue or pull request with the number of 172. (repository.issue)
(O número 172 só aparece no nome da branch; não há outra referência a issue nos commits nem na conversa.)

## Checagens locais
- bash scripts/check-production-checkout.sh → OK
- npx pnpm@9.15.4 quality → verde (typecheck ×3, lint, build, coverage, diff-coverage 100%)
- Smoke manual: NÃO feito. Não houve `pnpm dev` nesta sessão, então NÃO existem screenshots da tela.
- Preview da Vercel: ainda não existe (só aparece depois do push).
- Nota do vault `Dashboard - Telas e Rotas`: atualizada nesta sessão.

## gh label list (nomes)
bug, documentation, enhancement, product, security, architecture, operations, tech-debt
