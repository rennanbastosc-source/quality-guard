---
title: O hook de lembrete da quality-guard fica calado quando não dá para saber em que repo o commit roda
author: Rennanbastosc-source
date: 2026-12-10
branch: feat/qgt-005
cost: { minutes: 36, tokens: 661824 }
id: l-cb0180e2
scope: repo
status: active
src: agent
touches:
  - skills/quality-guard/scripts/commit_reminder.py
  - tests/python/conftest.py
  - tests/python/test_commit_reminder.py
  - tests/python/test_pr_facts.py
  - tests/python/test_kody_progress.py
  - ".github/workflows/ci.yml"
---

## Decided
Quando o alvo do commit só seria conhecido executando o shell (`cd $(mktemp -d)`, variável vazia, crase, pasta que ainda não existe, `cd` com aspas quebradas), o hook não lembra nada e libera. Antes ele caía no cwd da sessão e recusava o commit citando arquivos de outro repo (achado QG-002). O CI continua sendo o portão: perder um lembrete custa pouco, uma recusa errada custa uma tentativa e confunde o agente.
Os `cd` antes do commit são aplicados em ordem (com `&&`, `;`, quebra de linha ou dentro de `( … )`), e o `-C` vale só se estiver na própria chamada do `git commit`, não em outro `git` do comando.
`commit_reminder.py`, `pr_facts.py` e `kody_progress.py` chamam `sys.stdout.reconfigure(encoding="utf-8")` no início do `main` e leem o `git`/`gh`/`kodus` com `encoding="utf-8", errors="replace"`. No Windows, o Python 3.12 escreve num pipe em cp1252: o `🧪` do hook (e os emoji dos resumos do Kody e do monitor) levantam UnicodeEncodeError, o `except` do hook engole, e o lembrete simplesmente não aparece. Nomes de arquivo acentuados vindos do git também chegavam corrompidos.
`pr_facts.py` e `kody_progress.py` são testados com a saída real do `gh` e do `kodus` gravada da PR #7 (`tests/python/fixtures/`, recortada só para os campos que os scripts leem). O replay troca o `subprocess.run` e exige os MESMOS argumentos gravados: se o script passar a chamar o `gh` de outro jeito, o teste quebra e a fixture tem de ser regravada, em vez de o teste passar com um fake que aceita qualquer coisa.
O pytest roda com `--cov-fail-under=100` (linhas e branches) sobre `skills/`. Os blocos `if __name__ == "__main__"` entram por `runpy.run_path`, não por exclusão de cobertura, porque o do hook tem o `except` que impede o hook de derrubar o turno.
O `conftest.py` isola a config do git (GIT_CONFIG_GLOBAL) para os testes serem iguais em toda máquina; o teste `test_config_do_usuario_nao_muda_o_que_o_hook_ve` liga de propósito as configs que mudam a saída do git, porque isolar sozinho esconderia bug (ver o learning do diff coverage).

## Tried and ruled out
- Avaliar o cwd quando o alvo não resolve: era o comportamento antigo e é a causa do QG-002.
- Lembrar sem listar arquivos quando o alvo não resolve (opção B do achado): o texto genérico apareceria em todo comando com `$(...)`, e a regex ficaria maior sem ganho.
- `ensure_ascii=True` no JSON do hook: resolve só a saída do hook, não os prints do `kody_progress.py` nem a leitura dos subprocessos.

## Watch out
O hook lê o TEXTO do comando com regex. Um heredoc ou `python3 - <<EOF` que contenha a string `git commit` dispara o lembrete mesmo sem commit nenhum (aconteceu ao escrever os próprios testes). Para escrever teste ou doc com essa string, use a ferramenta de edição de arquivo, não o shell.
O corte do trecho antes do commit é no `git`, não no início do match: o COMMIT_RE engole o `;`/`&` anterior, e sem ele o CD_RE não reconhece o `cd`.

In the code: skills/quality-guard/scripts/commit_reminder.py (resolve, target_dir, CD_RE, GIT_C_RE); tests/python/test_commit_reminder.py (test_avalia_o_repo_para_onde_o_comando_vai, test_alvo_nao_resolvivel_fica_calado, test_reproducao_do_qg002_mktemp_fica_calado).
O teste do processo real (`test_processo_real_imprime_recusa_e_nunca_falha`) força `PYTHONIOENCODING=cp1252` para pegar o problema também no Linux. Sem isso, só o job Windows do CI veria.

In the code: skills/*/scripts/*.py (início de main, run/git); tests/python/test_commit_reminder.py.
Para regravar: um shim `gh` no PATH que chama o gh real e salva args+stdout, rodando `pr_facts.py 7 --repo rennanbastosc-source/quality-guard`; depois recortar os campos. `kodus pr reviews 7 --repo-id <id> --json --limit 5` para o monitor.

In the code: tests/python/conftest.py, tests/python/test_pr_facts.py (classe Gh), tests/python/test_kody_progress.py (classe Kodus), pyproject.toml (addopts), scripts/quality.sh.
