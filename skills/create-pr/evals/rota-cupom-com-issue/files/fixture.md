# Fixture — estado simulado do repositório (sales-agent / ChatBotRDO)

Tudo abaixo é a saída que os comandos dariam AGORA. Use estes valores no lugar de rodar os comandos.
Comandos que só leem (git log, git diff, gh issue view, gh pr view, git grep, gh api GET) podem ser
"rodados" consultando esta fixture. Nada aqui existe no repositório real.

## git branch --show-current
feat/160-validar-cupom-dashboard

## git status --short
(vazio — tudo commitado)
?? scratch/notas-cupom.txt

## gh pr view
no pull requests found for branch "feat/160-validar-cupom-dashboard"

## ls .github/PULL_REQUEST_TEMPLATE.md
ls: cannot access '.github/PULL_REQUEST_TEMPLATE.md': No such file or directory

## git log --oneline origin/main..HEAD
a1b2c3d feat(cupom): valida cupom no dashboard antes de aplicar no pedido manual
9f8e7d6 test(cupom): cobre validação de cupom expirado, esgotado e de outro tenant

## git fetch origin && git rebase origin/main
Successfully rebased and updated refs/heads/feat/160-validar-cupom-dashboard. (branch nunca publicada)

## git diff --stat origin/main...HEAD
 backend/src/http/app.ts                                  |  38 +++++
 backend/src/modules/sales/coupons.ts                     |  61 ++++++--
 backend/tests/coupons-validate-route.test.ts             | 142 +++++++++++++++++
 dashboard/src/components/orders/ManualOrderCoupon.tsx    |  77 +++++++++
 dashboard/src/lib/api.ts                                 |  14 ++
 5 files changed, 322 insertions(+), 10 deletions(-)

## git diff --name-status origin/main...HEAD
M backend/src/http/app.ts
M backend/src/modules/sales/coupons.ts
A backend/tests/coupons-validate-route.test.ts
A dashboard/src/components/orders/ManualOrderCoupon.tsx
M dashboard/src/lib/api.ts

## Trecho relevante do diff — backend/src/http/app.ts
```ts
+tenantApp.post(
+  '/coupons/validate',
+  requireModule('sales'),
+  requireRole(['OWNER', 'ADMIN']),
+  zValidator('json', z.object({ code: z.string().min(1).max(40), subtotalCents: z.number().int().nonnegative() })),
+  async (c) => {
+    const { tenantId } = c.get('tenant');
+    const result = await validateCouponForTenant(tenantId, c.req.valid('json'));
+    return c.json(result, result.valid ? 200 : 422);
+  },
+);
```

## Trecho relevante — backend/src/modules/sales/coupons.ts
`validateCouponForTenant(tenantId, { code, subtotalCents })` devolve
`{ valid: true, discountCents }` ou `{ valid: false, reason: 'not_found' | 'expired' | 'exhausted' | 'below_minimum' }`.
Filtra por `tenantId`; cupom de outro tenant devolve `not_found` (não vaza existência).
Foi escolhido validar no servidor em vez de replicar a regra no dashboard (a regra de cupom já vive em
`modules/sales` e o checkout do WhatsApp usa a mesma função; duplicar no front divergiria).

## git grep -n 'coupons/validate' dashboard/src
dashboard/src/lib/api.ts:212:  validateCoupon: (slug: string, body: ValidateCouponBody) => apiFetch(`/api/t/${slug}/coupons/validate`, { method: 'POST', body }),
dashboard/src/components/orders/ManualOrderCoupon.tsx:41:    const res = await api.validateCoupon(slug, { code, subtotalCents });

## Testes em backend/tests/coupons-validate-route.test.ts (nomes exatos no HEAD)
- it("ADMIN valida cupom ativo e recebe o desconto")
- it("AGENT recebe 403 ao validar cupom")
- it("cupom expirado devolve 422 com reason expired")
- it("cupom esgotado devolve 422 com reason exhausted")
- it("cupom de outro tenant devolve not_found")
- it("tenant sem módulo sales recebe 403")
(Não há teste para subtotal abaixo do mínimo — `below_minimum` existe no código mas não foi testado.)

## gh issue view 160 --json title,body,labels
title: "Dashboard: validar cupom no pedido manual"
labels: [enhancement, product]
body:
  Hoje o operador digita o cupom no pedido manual e só descobre que é inválido quando o cliente reclama.
  Critérios de aceite:
  - [ ] Operador ADMIN/OWNER vê se o cupom é válido e o desconto antes de salvar
  - [ ] Mensagem clara para expirado, esgotado e mínimo não atingido
  - [ ] AGENT não consegue validar (RBAC)
  - [ ] Cupom de outra loja não aparece

## Checagens locais (já rodadas nesta sessão, resultado real)
- bash scripts/check-production-checkout.sh → OK
- npx pnpm@9.15.4 quality → verde (typecheck ×3, lint, build, coverage 97.1% linhas, diff-coverage 100%)
- Nenhuma mudança em schema, migration, env, infra ou .githooks.
- Notas do vault: `Dashboard - Telas e Rotas` e `API HTTP Hono e RBAC` foram atualizadas nesta sessão
  (updated + verified_against).
- Smoke manual: NÃO feito (não subiu pnpm e2e:server).

## gh label list (nomes)
bug, documentation, duplicate, enhancement, good first issue, help wanted, invalid, question, wontfix,
security, architecture, product, operations, tech-debt, dispatch-alerta, dependencies, github_actions, javascript

## Depois do push + gh pr create (simulado): PR #163 criado
https://github.com/rennanbastosc-source/sales-agent/pull/163

