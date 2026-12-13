<!-- obsidian-full-sb:start -->
## Second Brain local (obsidian-full-sb)

Bloco mantido pelo plugin `obsidian-full-sb` (`preflight.py agents-block --write`). Não edite entre os marcadores: rode o comando de novo para atualizar.

- **Vault deste repo:** `second_brain_quality_guard`, na pasta `vault/`, projeto `quality-guard` (declarado em `.obsidian-vault.toml`).
- **MCP `vault`:** lê e grava diretamente em `<repo>/vault` (`plugin:obsidian-full-sb:vault` no Claude Code, `vault` no Antigravity). O servidor valida cada gravação contra o esquema; `trusted_vaults` autoriza escrita.
- **Leitor humano:** use `bin/vault-viewer` para navegar pelo vault.
- **Carregue a skill da pasta antes de gravar**, e de novo depois de cada compactação de contexto:

| Pasta do vault | Skill |
|---|---|
| `60-Achados/` | `vault-achados` |
| `70-Todos/` | `vault-todos` |
| `10-Daily/` | `vault-historico` |
| `20-Learnings/`, `30-Pointers/`, `00-Inbox/` | `vault-learnings` |
| `40-Projects/`, `50-Archive/`, `_templates/`, notas na raiz (Home, MOCs) | `vault-docs` |

- **Início de sessão:** leia `40-Projects/quality-guard/docs/_Docs-Index.md` pelo MCP `vault`.
- **Antes de planejar ou mudar código coberto por nota, consulte o vault** com a skill `vault-busca` (só leitura; o vault vivo é o do checkout principal, não a cópia da worktree). Se um ADR ou um achado `em-decisao` contraria o pedido, mostre a decisão e pergunte antes de implementar.
- **MCP `vault` sem tools:** siga a skill `vault-setup`. Até lá, leia `vault/` direto, só para leitura. Sem confiança em `trusted_vaults`, o MCP mantém as tools de leitura e não permite gravar.
- **Anti-drift:** a nota que cobre código (`covers` + `verified_against`) é conferida depois de commit, merge e pull e no `pre-push` (`drift_check.py`). Nota divergente é corrigida na mesma branch, com a skill `vault-docs`; o código é a fonte da verdade.
- **Antes de publicar uma PR:** use `vault-indexacao` para conferir as mudanças da branch e leve as notas de módulo afetadas na mesma PR do código.
- **Depois de cada merge na branch principal:** registre o merge no vault com `vault-historico`. Publique os registros acumulados em lote quando o usuário pedir.
<!-- obsidian-full-sb:end -->
