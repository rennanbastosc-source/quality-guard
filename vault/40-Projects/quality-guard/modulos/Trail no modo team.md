---
type: project
created: 2026-12-13
updated: 2026-12-13
status: active
project: "quality-guard"
module: "trail"
verified_against: "6d1bfdf"
covers:
  - ".claude/settings.json"
  - ".trail/hook.cjs"
  - ".trail/README.md"
  - ".trail/.gitignore"
  - "tests/trail-session-start.test.mjs"
tags:
  - project
  - quality-guard
  - modulo
  - modulo/trail
---

# Trail no modo team

## Objetivo
Liga o trail ao repo no modo team: os learnings das sessões ficam versionados em `.trail/learnings/` e o hook `SessionStart` do Claude Code entrega esse conhecimento a qualquer sessão no checkout. Com o trail instalado na máquina, o hook passa a vez para ele. Sem o trail, o próprio hook lista os learnings para o agente e oferece instalar (`.trail/README.md`).

## Arquitetura e ponteiros

| Arquivo | Papel |
| :--- | :--- |
| `.claude/settings.json` | registra o `SessionStart`: `node ${CLAUDE_PROJECT_DIR}/.trail/hook.cjs session-start`, timeout 10 s, sem shell |
| `.trail/hook.cjs:11` | `PKGS`: `@trailhq/trail-code`, `@nanonets/graft` (nome antigo) e `@trailhq/trail`. Qualquer um serve e o de versão mais nova vence |
| `.trail/hook.cjs:18` | `remembered`: lê `claudeDist` de `~/.trail/install.json` (ou `$TRAIL_HOME`) só se o arquivo for do usuário e ninguém mais puder gravar nele |
| `.trail/hook.cjs:30` | `fromPkg` / `pkgAbove` / `onPath`: acham o `dist/claude` do pacote via `require.resolve` e pelos binários `trail`/`graft` no PATH |
| `.trail/hook.cjs:88` | `best`: escolhe, entre os candidatos que têm o arquivo pedido, o de maior versão (`versionOf`, `newer`) |
| `.trail/hook.cjs:99` | `outsideCheckout`: só aceita caminho real fora do checkout, nos fallbacks de npm global e Volta |
| `.trail/hook.cjs:110` | `query`: `execFileSync` sem shell, cwd no home, timeout de 500 ms (`QUERY_TIMEOUT_MS`) |
| `.trail/hook.cjs:131` | `npmGlobalCandidates`: `npm root -g` pelo `npm-cli.js` do Node em execução |
| `.trail/hook.cjs:161` | `voltaCandidates`: `volta which trail|graft` e os `node_modules` do prefixo |
| `.trail/hook.cjs:177` | `entry`: monta os candidatos (os de npm e Volta só no session-start) e devolve `hooks.js` ou `pre-bash.js` |
| `.trail/hook.cjs:193` | `offerTrail`: sem trail, lê até 12 learnings vivos e escreve o `additionalContext` (ou `additional_context` no Cursor) |
| `.trail/hook.cjs:235` | `liveFiles`: descarta learnings `held`/`replaced`/`retired` e os substituídos por um mais novo |
| `.trail/hook.cjs:271` | `flatLine`: limpa caracteres de controle e o prefixo `[trail]` dos campos antes de mostrar |
| `.trail/.gitignore` | deixa fora do git o que é de cada máquina: `statusline.cjs`, `cache/`, `install.json` |
| `tests/trail-session-start.test.mjs` | 5 testes `node --test` que rodam o hook num checkout temporário com `execFileSync` interceptado |

## Fluxos
`SessionStart` → `node .trail/hook.cjs session-start` → `entry("hooks.js", true)` procura o trail em `install.json`, nos pacotes resolvidos do checkout e do Node, no PATH, no npm global e no Volta → achou: `import()` do `hooks.js` e `main("session-start")`, e um erro ali é engolido → não achou: `offerTrail` imprime os learnings vivos como contexto.

O evento `pre-bash` (`.trail/hook.cjs:187`) usa só a busca sem subprocesso e procura `pre-bash.js`; sem trail, não faz nada.

## Invariantes e cuidados
- O hook nunca pode travar a sessão: toda falha de descoberta ou de import vira no-op, e as consultas externas têm timeout de 500 ms.
- `pre-bash` roda antes de todo comando shell: não pode disparar `npm`/`volta` (o teste "skips queries on pre-bash" cobre isso).
- O `settings.json` chama `node` direto com `args`, sem shell (`0527867`). O primeiro teste confere `command: "node"` e os `args` exatos.
- Os fallbacks de npm e Volta só aceitam caminhos fora do checkout (`outsideCheckout`): um repo clonado não consegue plantar um `dist/claude` para o hook importar.
- `install.json`, `cache/` e `statusline.cjs` são da máquina e não vão para o git. Os learnings vão, junto da mudança que os originou.
- `node --test` do [[Gate e CI do repo]] roda `tests/trail-session-start.test.mjs`.

## Relacionados
- [[Gate e CI do repo]] · [[Hook de commit]] · [[Plugin e instalacao]]
