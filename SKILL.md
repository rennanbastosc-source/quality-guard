---
name: quality-guard
description: >-
  Checklist de testes, complexidade (CC <= 15) e verificação final antes de
  pedir commit, push ou abrir/atualizar PR. Use ao encerrar uma mudança de
  código ou escrever/revisar testes. Não dispare em tarefas só de leitura.
---

# Quality Guard

O CI do GitHub Actions é o portão oficial de merge. Esta skill garante que o
código chegue verde na primeira tentativa, com testes robustos e baixa complexidade.

## 1. Complexidade (CC ≤ 15)

- Mantenha toda função nova ou alterada com CC ≤ 15 (cobrado pelo linter do
  projeto: ESLint `complexity`, Ruff `C901`, `gocyclo`/`cyclop`, RuboCop).
- Quebre funções grandes por responsabilidade coesa (validação, decisão,
  mapeamento, persistência) — nunca com helpers artificiais só para burlar a
  métrica, nem adicionando `eslint-disable` / `noqa` sem motivo explícito.
- Em arquivos legados com teto ratchet no linter, nunca aumente o teto; ao
  refatorar, reduza ou remova o override.

## 2. Testes unitários e de integração (caminho feliz sozinho é falso verde)

Toda mudança de comportamento em domínio, rotas, services, workers, repositórios
ou hooks exige teste novo ou atualizado cobrindo:

1. **Casos de borda pertinentes ao contrato/domínio:** `null`/`undefined`,
   vazios, zeros, negativos, strings longas e limites máximos/mínimos
   (especialmente em fronteiras HTTP, schemas, cálculos, paginação e regras de
   negócio).
2. **Fluxos de exceção:** entradas com tipos inválidos, falhas de
   autenticação/permissão (RBAC/isolamento), erros simulados na fronteira de
   dependências externas (timeout, 4xx/5xx, payload inválido em APIs/LLM/storage)
   e **erros reais de banco** provocados contra o banco em memória (`UNIQUE`,
   FK inválida, conflito de versão/concorrência).
3. **Ramificações lógicas:** exercite todos os ramos `if`/`else`, `switch`,
   ternários e `try`/`catch` adicionados ou alterados (100% das linhas e
   branches do diff).
4. **Asserções fortes:** não aceite apenas "não deu erro" (`not.toThrow()`,
   `toBeDefined()`). Verifique o retorno exato, o **estado persistido/alterado**
   (lendo de volta do banco/store quando houver escrita) ou o código/mensagem
   exata da exceção.

### Regras de isolamento e integridade dos testes

- **Banco real em integração:** rotas, services e repositórios devem exercitar
  banco real em memória (`:memory:` com migrations, PGlite ou banco de teste).
  Nunca mocke o módulo de banco (nem por injeção de objeto fake) nem o próprio
  módulo sob teste.
- **Mock apenas na fronteira:** rede externa, APIs/LLM, relógio, aleatoriedade
  e runtime do framework.
- **UI tocada:** quando houver suíte de UI, adicione/atualize teste que
  renderize e interaja com o comportamento alterado.
- **Sem atalhos:** nunca enfraqueça assertions, baixe thresholds ou apague teste
  para ficar verde.

## 3. Verificação local (sem repetir suíte à toa)

1. **Durante a iteração:** rode só o check estreito do alvo (teste do arquivo,
   typecheck e linter do pacote).
2. **Antes de pedir commit/push:** descubra o entrypoint de verificação do repo
   (`AGENTS.md` > `package.json` `quality` > `Makefile` / `pytest`) e rode-o
   **uma única vez** com a árvore pronta.
3. **Se falhar:** corrija iterando no comando estreito e repita o entrypoint
   único ao fechar (máximo 3 rodadas; se persistir, pare e reporte a causa).
4. **Diff só de `*.md`:** pule a suíte completa, salvo se existir teste que
   valide documentação.
