"""Hook PreToolUse que lembra a quality-guard antes de um `git commit` com código.

Repos git reais em pasta temporária; o estado do lembrete vai para tmp_path.
"""
from __future__ import annotations

import io
import json
import os
import runpy
import subprocess
import sys

import pytest

from conftest import SCRIPTS, load


@pytest.fixture
def cr(monkeypatch, tmp_path):
    module = load("commit_reminder")
    monkeypatch.setattr(module, "STATE", tmp_path / "state" / "reminded.json")
    return module


def q(path) -> str:
    """Caminho citado para o comando: barra normal funciona no git e no shlex, também no Windows."""
    return "'" + path.as_posix() + "'"


def hook(cr, monkeypatch, capsys, command: str, cwd) -> str | None:
    """Roda o hook como o Claude Code roda e devolve o motivo da recusa (None = calado)."""
    payload = {"tool_input": {"command": command}, "cwd": str(cwd)}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert cr.main() == 0
    out = capsys.readouterr().out.strip()
    if not out:
        return None
    decision = json.loads(out)["hookSpecificOutput"]
    assert decision["hookEventName"] == "PreToolUse"
    assert decision["permissionDecision"] == "deny"
    return decision["permissionDecisionReason"]


@pytest.fixture
def run_hook(cr, monkeypatch, capsys):
    return lambda command, cwd: hook(cr, monkeypatch, capsys, command, cwd)


# --- quando o hook fica calado -------------------------------------------------------------

def test_comando_sem_git_commit_sai_calado_sem_gravar_estado(cr, run_hook, make_repo):
    repo = make_repo()
    repo.write("app.py")
    repo.git("add", "app.py")
    assert run_hook("git status && git commit-tree HEAD^{tree}", repo.path) is None
    assert not cr.STATE.exists()


def test_stdin_invalido_sai_calado(cr, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("não é json"))
    assert cr.main() == 0
    assert capsys.readouterr().out == ""


def test_fora_de_repo_git_sai_calado(run_hook, tmp_path):
    assert run_hook("git commit -m x", tmp_path) is None


def test_commit_so_de_documentacao_sai_calado(run_hook, make_repo):
    repo = make_repo()
    repo.write("README.md")
    repo.write(".obsidian-vault.toml")
    repo.write("vault/70-Todos/nota.toml")
    repo.write("notas.TXT")
    repo.git("add", "-A")
    assert run_hook("git commit -m docs", repo.path) is None


def test_commit_com_config_do_vault_e_toml_de_codigo_lembra(run_hook, make_repo):
    repo = make_repo()
    repo.write(".obsidian-vault.toml")
    repo.write("pyproject.toml")
    repo.git("add", "-A")

    reason = run_hook("git commit -m config", repo.path)
    assert "1 arquivo(s) de código (pyproject.toml)" in reason


def test_commit_sem_nada_preparado_sai_calado(run_hook, make_repo):
    repo = make_repo()
    repo.write("app.py")
    repo.commit_all()
    assert run_hook("git commit -m vazio", repo.path) is None


# --- lembrete uma vez por conteúdo ---------------------------------------------------------

def test_codigo_preparado_lembra_uma_vez_por_conteudo(cr, run_hook, make_repo):
    repo = make_repo()
    repo.write("README.md")
    repo.write("src/app.py", "print(1)\n")
    repo.git("add", "-A")

    reason = run_hook("git commit -m feat", repo.path)
    assert reason.startswith("🧪 quality-guard: este commit leva 1 arquivo(s) de código (src/app.py)")
    assert json.loads(cr.STATE.read_text())[str(repo.path)]

    # Mesmo conteúdo: a segunda tentativa passa.
    assert run_hook("git commit -m feat", repo.path) is None

    # Mudou o conteúdo: o lembrete volta uma vez.
    repo.write("src/app.py", "print(2)\n")
    repo.git("add", "-A")
    assert "src/app.py" in run_hook("git commit -m feat", repo.path)


def test_estado_corrompido_e_recriado(cr, run_hook, make_repo):
    repo = make_repo()
    repo.write("app.py")
    repo.git("add", "app.py")
    cr.STATE.parent.mkdir(parents=True)
    cr.STATE.write_text("{quebrado")
    assert run_hook("git commit -m x", repo.path) is not None
    assert str(repo.path) in json.loads(cr.STATE.read_text())


def test_lista_no_maximo_oito_arquivos_e_conta_o_resto(run_hook, make_repo):
    repo = make_repo()
    for i in range(10):
        repo.write(f"m{i}.py")
    repo.git("add", "-A")
    reason = run_hook("git commit -m muitos", repo.path)
    assert "10 arquivo(s) de código" in reason
    assert "m7.py (+2)" in reason
    assert "m8.py" not in reason


# --- em que repo o commit roda (QG-002) ----------------------------------------------------

@pytest.fixture
def two_repos(make_repo):
    """cwd com código preparado e não rastreado; alvo com código preparado em outro arquivo."""
    cwd = make_repo("cwd")
    cwd.write("cwd_only.py")
    cwd.git("add", "cwd_only.py")
    cwd.write("solto.toml")
    target = make_repo("alvo")
    target.write("alvo.py")
    target.git("add", "alvo.py")
    return cwd, target


@pytest.mark.parametrize("template", [
    "cd {t} && git commit -m x",
    "cd {t}; git commit -m x",
    "cd {t}\ngit commit -m x",
    "(cd {t} && git commit -m x)",
    "git -C {t} commit -m x",
    "git -C {t} -c user.name=x commit -m x",
    "W={t}; cd $W && git commit -m x",
    "W={t}; git -C ${{W}} commit -m x",
    # Thread do Kody na PR #8: `cd` seguido de `||`, `|` ou redirecionamento.
    "cd {t} || exit 1; git commit -m x",
    "cd {t} 2>/dev/null && git commit -m x",
    "cd {t}>/dev/null; git commit -m x",
    "cd {t} | true\ngit commit -m x",
    # Thread do Kody na PR #8: só o `cd` de um subshell fechado antes do commit é ignorado.
    "(cd /tmp && pwd); cd {t} && git commit -m x",
    "X=$(cd /tmp && pwd); cd {t}; git commit -m x",
    # Thread do Kody na PR #8 (2ª rodada): parênteses citados ou escapados não são subshell.
    "echo \"(\"; cd {t}; echo \")\"; git commit -m x",
    "echo '('; cd {t}; echo ')'; git commit -m x",
    "echo \\(; cd {t}; echo \\); git commit -m x",
    # Thread do Kody na PR #8 (3ª rodada): apóstrofo em comentário e continuação de linha.
    "echo ok # don't\ncd {t} && git commit -m x",
    "true && \\\ncd {t} && git commit -m x",
    "echo $'it\\'s'; cd {t}; git commit -m x",
    "echo $\"x\"; cd {t}; git commit -m x",
    "echo a#b; cd {t}; git commit -m x",
])
def test_avalia_o_repo_para_onde_o_comando_vai(run_hook, two_repos, template):
    cwd, target = two_repos
    reason = run_hook(template.format(t=q(target.path)), cwd.path)
    assert reason is not None
    assert "alvo.py" in reason
    assert "cwd_only.py" not in reason


@pytest.mark.parametrize("template", [
    "(cd {t} && git status); git commit -m x",
    "(cd {t}; ls) && git commit -m x",
    "echo $(cd {t} && pwd); git commit -m x",
])
def test_cd_de_subshell_fechado_antes_do_commit_nao_muda_o_alvo(run_hook, two_repos, template):
    """Thread do Kody na PR #8: o `cd` morre com o subshell, e o commit roda no cwd."""
    cwd, target = two_repos
    reason = run_hook(template.format(t=q(target.path)), cwd.path)
    assert "cwd_only.py" in reason
    assert "alvo.py" not in reason


@pytest.mark.parametrize("template", [
    "echo \"pronto; cd {t}\" && git commit -m x",
    "echo 'x && cd {t}'; git commit -m x",
    "printf %s \\; cd {t}; git commit -m x",
    "echo \"a \\\" ; cd {t}\"; git commit -m x",
    "# cd {t}\ngit commit -m x",
    "true # ; cd {t}\ngit commit -m x",
])
def test_cd_entre_aspas_ou_escapado_nao_e_comando(run_hook, two_repos, template):
    """Thread do Kody na PR #8 (2ª rodada): `cd` dentro de string não muda o diretório."""
    cwd, target = two_repos
    reason = run_hook(template.format(t=target.path.as_posix()), cwd.path)
    assert "cwd_only.py" in reason
    assert "alvo.py" not in reason


def test_cd_sem_argumento_vai_para_a_home(run_hook, two_repos, monkeypatch):
    cwd, target = two_repos
    monkeypatch.setenv("HOME", str(target.path))
    monkeypatch.setenv("USERPROFILE", str(target.path))
    assert "alvo.py" in run_hook("cd && git commit -m x", cwd.path)


def test_cds_relativos_sao_aplicados_em_ordem(run_hook, make_repo):
    outer = make_repo("fora")
    inner = make_repo("dentro")
    inner.write("sub/x.py")
    inner.git("add", "-A")
    reason = run_hook("cd ..; cd dentro && git -C sub commit -m x", outer.path)
    assert "sub/x.py" in reason


def test_reproducao_do_qg002_mktemp_fica_calado(run_hook, two_repos):
    """O achado: `T=$(mktemp -d); cd $T; …` recusava citando arquivo não rastreado do cwd."""
    cwd, _ = two_repos
    command = "T=$(mktemp -d); cd $T; git init -q; git add f.js; git commit -m i"
    assert run_hook(command, cwd.path) is None


@pytest.mark.parametrize("command", [
    "cd $NAO_DEFINIDA_QG && git commit -m x",
    "cd `pwd`/x && git commit -m x",
    "cd /nao/existe/qg && git commit -m x",
    "git -C /nao/existe/qg commit -m x",
    "cd pasta'quebrada && git commit -m x",
])
def test_alvo_nao_resolvivel_fica_calado(run_hook, two_repos, command):
    cwd, _ = two_repos
    assert run_hook(command, cwd.path) is None


def test_git_c_de_outro_comando_nao_muda_o_alvo(run_hook, two_repos):
    cwd, target = two_repos
    reason = run_hook(f"git -C {q(target.path)} status && git commit -m x", cwd.path)
    assert "cwd_only.py" in reason
    assert "alvo.py" not in reason


def test_cd_dentro_da_mensagem_do_commit_e_ignorado(run_hook, two_repos):
    cwd, target = two_repos
    reason = run_hook(f'git commit -m "doc: cd {target.path.as_posix()}; ver"', cwd.path)
    assert "cwd_only.py" in reason


def test_alvo_com_codigo_lembra_mesmo_com_cwd_sem_codigo(run_hook, make_repo):
    """Lacuna do QG-002: cwd sem código preparado não pode esconder o código do alvo."""
    cwd = make_repo("limpo")
    target = make_repo("alvo")
    target.write("alvo.py")
    target.git("add", "alvo.py")
    assert "alvo.py" in run_hook(f"cd {q(target.path)}; git commit -m x", cwd.path)


# --- o que o commit vai levar --------------------------------------------------------------

def test_add_com_caminhos_considera_so_esses_caminhos(run_hook, make_repo):
    repo = make_repo()
    repo.write("base.py")
    repo.commit_all()
    repo.write("README.md")
    repo.write("outro.py")
    assert run_hook("git add README.md && git commit -m doc", repo.path) is None
    repo.write("novo.py")
    reason = run_hook("git add novo.py nao_existe && git commit -m x", repo.path)
    assert "novo.py" in reason
    assert "outro.py" not in reason


def test_add_de_pasta_pega_arquivos_dentro_dela_relativos_ao_cwd(run_hook, make_repo):
    repo = make_repo()
    repo.write("pkg/base.py")
    repo.commit_all()
    repo.write("pkg/sub/novo.py")
    repo.write("pkg/base.py", "mudou\n")
    reason = run_hook("git add sub base.py && git commit -m x", repo.path / "pkg")
    assert "pkg/sub/novo.py" in reason
    assert "pkg/base.py" in reason


@pytest.mark.parametrize("add", ["git add .", "git add -A", "git add -u", "git add", "git add 'quebrado"])
def test_add_amplo_ou_ilegivel_aproxima_pela_arvore_toda(run_hook, make_repo, add):
    repo = make_repo()
    repo.write("base.py")
    repo.commit_all()
    repo.write("base.py", "mudou\n")
    repo.write("novo.py")
    reason = run_hook(f"{add} && git commit -m x", repo.path)
    assert "base.py" in reason


@pytest.mark.parametrize("flag", ["-a", "--all", "-am"])
def test_commit_all_inclui_modificados_nao_preparados(run_hook, make_repo, flag):
    repo = make_repo()
    repo.write("base.py")
    repo.commit_all()
    repo.write("base.py", "mudou\n")
    command = f"git commit {flag} 'msg'" if flag == "-am" else f"git commit {flag} -m msg"
    assert "base.py" in run_hook(command, repo.path)


def test_commit_all_lembra_de_novo_quando_a_arvore_muda(run_hook, make_repo):
    repo = make_repo()
    repo.write("base.py")
    repo.commit_all()
    repo.write("base.py", "v1\n")
    assert run_hook("git commit -a -m x", repo.path) is not None
    assert run_hook("git commit -a -m x", repo.path) is None
    repo.write("base.py", "v2\n")
    assert run_hook("git commit -a -m x", repo.path) is not None


# --- como o Claude Code chama: processo de verdade ----------------------------------------

def test_processo_real_imprime_recusa_e_nunca_falha(make_repo, tmp_path):
    repo = make_repo()
    repo.write("app.py")
    repo.git("add", "app.py")
    # cp1252 é o que o Python 3.12 usa num pipe do Windows: o 🧪 tem de sair mesmo assim.
    env = {**os.environ, "HOME": str(tmp_path), "USERPROFILE": str(tmp_path),
           "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    payload = json.dumps({"tool_input": {"command": "git commit -m x"}, "cwd": str(repo.path)})
    r = subprocess.run([sys.executable, str(SCRIPTS["commit_reminder"])], input=payload,
                       capture_output=True, text=True, env=env, encoding="utf-8")
    assert r.returncode == 0
    decision = json.loads(r.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert decision["permissionDecisionReason"].startswith("🧪 quality-guard")
    assert (tmp_path / ".cache" / "quality-guard" / "reminded.json").exists()


def test_excecao_vira_aviso_e_libera(make_repo, tmp_path, monkeypatch, capsys):
    """Hook nunca derruba o turno: estado num caminho impossível vira aviso no stderr."""
    repo = make_repo()
    repo.write("app.py")
    repo.git("add", "app.py")
    blocker = tmp_path / "home"
    blocker.write_text("arquivo no lugar da pasta home")
    monkeypatch.setenv("HOME", str(blocker))
    monkeypatch.setenv("USERPROFILE", str(blocker))
    payload = json.dumps({"tool_input": {"command": "git commit -m x"}, "cwd": str(repo.path)})
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    with pytest.raises(SystemExit) as exit_:
        runpy.run_path(str(SCRIPTS["commit_reminder"]), run_name="__main__")
    assert exit_.value.code == 0
    out = capsys.readouterr()
    assert out.out == ""
    assert out.err.startswith("quality-guard hook: ")


def test_config_do_usuario_nao_muda_o_que_o_hook_ve(run_hook, make_repo, monkeypatch):
    """Learning do diff coverage: isolar a config esconde bug. Aqui ela é ligada de propósito."""
    hostile = {"diff.mnemonicPrefix": "true", "diff.noprefix": "true", "diff.relative": "true",
               "color.ui": "always", "color.diff": "always", "core.quotepath": "true",
               "status.relativePaths": "true"}
    monkeypatch.setenv("GIT_CONFIG_COUNT", str(len(hostile)))
    for i, (key, value) in enumerate(hostile.items()):
        monkeypatch.setenv(f"GIT_CONFIG_KEY_{i}", key)
        monkeypatch.setenv(f"GIT_CONFIG_VALUE_{i}", value)
    repo = make_repo()
    repo.write("base.py")
    repo.commit_all()
    repo.write("pkg/ação.py")
    repo.write("base.py", "mudou\n")
    reason = run_hook("git add ação.py && git commit -a -m x", repo.path / "pkg")
    assert "2 arquivo(s) de código (base.py, pkg/ação.py)" in reason
