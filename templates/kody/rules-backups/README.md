# Backups das Kody Rules

Snapshots das Kody Rules da organização no Kodus, um por mudança. O plano free aceita **10 rules ativas**, então a suite fica com 10 rules **globais** (`repository: "global"`, path `**/*`), escritas sem depender de linguagem para valer em todos os repositórios.

| Arquivo | Momento |
|---|---|
| `2026-12-10-1-original.json` | Estado antes de qualquer mudança |
| `2026-12-10-2-antes-plano-repo-unico.json` | Depois de apagar a rule de convenções do Rails |
| `2026-12-10-3-antes-suite-global.json` | Primeiro plano, com as 10 rules presas a um repo só |
| `2026-12-10-4-antes-recriar-3.json` | Suite global aplicada, com 3 rules ainda restritas a algumas extensões |
| `2026-12-10-5-suite-global-atual.json` | Suite global atual: 10 ativas, nenhuma com filtro de linguagem |

## O que fica de fora

Este repo é público, então os snapshots são uma versão limpa do `kodus rules view --json`:

- Rules globais guardam `title`, `rule`, `severity`, `status`, `scope` e `path`, o suficiente para recriá-las.
- Rules de um repo só (`repository: "repo-specific"`) guardam só `title`, `severity` e `status`. O texto delas descreve falhas de repositórios privados.
- Não entram UUIDs, IDs de time e de repositório nem os exemplos de código.

O dump completo fica fora do git, na máquina do mantenedor.

## Restaurar uma rule global

```sh
F=templates/kody/rules-backups/2026-12-10-5-suite-global-atual.json
jq -r '.rules[] | select(.status=="active") | .title' "$F"     # o que estava ativo
jq -c '.rules[] | select(.title=="<título>")' "$F"             # o texto de uma rule

# Recriar: pause antes uma ativa (kodus rules pause --uuid <uuid>) para não passar de 10
kodus rules create --repo-id global --path '**/*' --scope file \
  --severity <severity> --title "<title>" --rule "<rule>"
```

Uma rule criada **sem exemplos** roda em todas as extensões. Ao reaproveitar uma rule antiga com `kodus rules update`, o Kody mantém os exemplos dela, que a CLI não edita, e deduz deles um filtro de extensões (por exemplo, só shell). Por isso, para mudar o alcance de uma rule, crie outra em vez de atualizar.

Mexa nas rules só quando nenhuma revisão estiver em andamento: o check `Kody Code Review` de todas as PRs abertas deve estar `completed`.
