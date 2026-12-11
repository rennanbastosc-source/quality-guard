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
jq -c '.rules[] | select(.title=="<título>" and .status=="active")' "$F"   # o texto de uma rule

# Recriar: pause antes uma ativa (kodus rules pause --uuid <uuid>) para não passar de 10
kodus rules create --repo-id global --path '**/*' --scope file \
  --severity <severity> --title "<title>" --rule "<rule>"
```

O snapshot repete títulos: as 3 rules recriadas em 2026-12-10 (migrations, auth e guards) aparecem na versão nova, ativa, e na antiga, pausada, que ficava presa a poucas extensões. Por isso a busca filtra `.status=="active"`; tire o filtro só para ver a versão antiga.

O Kody deduz de cada rule um filtro de extensões (`fileScope.extensions` no `kodus rules view --json`) a partir dos **exemplos** e do **texto**. No teste de restauração, as 7 rules ativas sem exemplos ficaram sem filtro. Já a versão antiga da rule de migrations, recriada sem exemplos, ficou restrita a 10 extensões por causa do texto. As 3 rules recriadas em 2026-12-10 (migrations, auth e guards) terminam com a frase "This rule is language-agnostic: apply it to every source, script, configuration, SQL and CI file…", e com ela ficaram sem filtro. Ao recriar uma rule, conserve essa frase e confira o filtro alguns segundos depois de criar.

Para mudar o alcance de uma rule, crie outra em vez de atualizar: o `kodus rules update` mantém os exemplos antigos, que a CLI não edita.

## Restauração testada

Em 2026-12-11, as 16 rules globais de `2026-12-10-5-suite-global-atual.json` foram recriadas no Kodus a partir deste JSON, como cópias com o prefixo `[restore-test]`. Título, texto, severidade, escopo e path saíram idênticos aos do snapshot. Com 10 rules ativas, cada rule nova nasce `paused` e `lockedByPlan`, sem tirar nenhuma ativa do lugar. Por isso dá para testar sem afetar revisões, e por isso uma restauração de verdade precisa pausar antes as rules que vão sair. As cópias foram apagadas e o estado conferido igual ao de antes.

Mexa nas rules só quando nenhuma revisão estiver em andamento: o check `Kody Code Review` de todas as PRs abertas deve estar `completed`.
