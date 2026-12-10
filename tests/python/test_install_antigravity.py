"""scripts/install-antigravity.sh: links das skills do plugin em ~/.gemini/config/skills.

Roda o script de verdade (bash) com AGY_SKILLS_DIR numa pasta temporária. Links simbólicos no
Windows exigem privilégio e o Antigravity lá usa outro caminho: os testes rodam só em POSIX.
"""
from __future__ import annotations

import os
import subprocess
import sys

import pytest

from conftest import ROOT

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="links simbólicos e bash: só POSIX")

SCRIPT = ROOT / "scripts" / "install-antigravity.sh"
SKILLS = ("quality-guard", "create-pr", "merge-pr")
REAL_ROOT = ROOT.resolve()


@pytest.fixture
def dest(tmp_path):
    config = tmp_path / ".gemini" / "config"
    config.mkdir(parents=True)
    return config / "skills"


def run(dest, *args):
    env = {**os.environ, "AGY_SKILLS_DIR": str(dest)}
    r = subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env)
    return r.returncode, r.stdout, r.stderr


def target(skill: str) -> str:
    return str(REAL_ROOT / "skills" / skill)


def test_cria_os_tres_links_para_o_clone(dest):
    code, out, _ = run(dest)
    assert code == 0
    for s in SKILLS:
        link = dest / s
        assert link.is_symlink()
        assert os.readlink(link) == target(s)
        assert f"criado   {s} -> {target(s)}" in out
    # A skill funciona pelo link: SKILL.md e os scripts dela (marcador <base da skill>/scripts/).
    assert (dest / "merge-pr" / "SKILL.md").is_file()
    assert (dest / "merge-pr" / "scripts" / "pr_facts.py").is_file()


def test_segunda_execucao_nao_muda_nada(dest):
    run(dest)
    code, out, _ = run(dest)
    assert code == 0
    assert out.splitlines() == [f"ok       {s}" for s in SKILLS]


def test_corrige_link_quebrado_do_qgt004(dest):
    """O caso desta máquina: links para ~/.agents/skills/<skill>, pasta que foi para o backup."""
    dest.mkdir()
    old = "/home/alguem/.agents/skills/merge-pr"
    (dest / "merge-pr").symlink_to(old)
    code, out, _ = run(dest)
    assert code == 0
    assert f"corrigido merge-pr (apontava para {old})" in out
    assert os.readlink(dest / "merge-pr") == target("merge-pr")


def test_recusa_sobrescrever_copia_de_verdade_e_segue_com_as_outras(dest):
    copia = dest / "create-pr"
    copia.mkdir(parents=True)
    (copia / "SKILL.md").write_text("cópia manual")
    code, out, err = run(dest)
    assert code == 1
    assert "recusado create-pr" in err
    assert (copia / "SKILL.md").read_text() == "cópia manual"
    assert not copia.is_symlink()
    assert (dest / "quality-guard").is_symlink()
    assert (dest / "merge-pr").is_symlink()


def test_sem_antigravity_instalado_sai_1_sem_criar_nada(tmp_path):
    dest = tmp_path / "nao-existe" / "skills"
    code, _, err = run(dest)
    assert code == 1
    assert "Antigravity não encontrado" in err
    assert not dest.parent.exists()


def test_check_confere_sem_mexer(dest):
    code, out, _ = run(dest, "--check")
    assert code == 1
    assert out.count("falta    ") == 3
    assert not dest.exists()

    run(dest)
    code, out, _ = run(dest, "--check")
    assert code == 0
    assert out.count("ok       ") == 3


def test_check_acusa_link_para_outro_lugar(dest):
    run(dest)
    (dest / "quality-guard").unlink()
    (dest / "quality-guard").symlink_to("/tmp/outro-clone/skills/quality-guard")
    code, out, _ = run(dest, "--check")
    assert code == 1
    assert "falta    quality-guard" in out


def test_uninstall_remove_so_os_links_deste_clone(dest):
    run(dest)
    (dest / "merge-pr").unlink()
    (dest / "merge-pr").symlink_to("/tmp/outro-clone/skills/merge-pr")
    code, out, _ = run(dest, "--uninstall")
    assert code == 0
    assert not (dest / "quality-guard").exists()
    assert not (dest / "create-pr").exists()
    assert (dest / "merge-pr").is_symlink()
    assert "ignorado  merge-pr (não é link para este clone)" in out


def test_opcao_desconhecida_sai_2(dest):
    code, _, err = run(dest, "--forca")
    assert code == 2
    assert err.startswith("uso: ")


sem_root = pytest.mark.skipif(
    hasattr(os, "geteuid") and os.geteuid() == 0, reason="root ignora permissão de pasta"
)


def test_skill_ausente_no_clone_nao_vira_link_quebrado(tmp_path, dest):
    """Thread do Kody na PR #9: o install não liga nem chama de ok uma skill que o clone não tem."""
    clone = tmp_path / "clone"
    (clone / "scripts").mkdir(parents=True)
    (clone / "scripts" / SCRIPT.name).write_text(SCRIPT.read_text())
    for s in ("quality-guard", "create-pr"):
        (clone / "skills" / s).mkdir(parents=True)
    env = {**os.environ, "AGY_SKILLS_DIR": str(dest)}
    r = subprocess.run(["bash", str(clone / "scripts" / SCRIPT.name)],
                       capture_output=True, text=True, env=env)
    assert r.returncode == 1
    assert "ausente  merge-pr" in r.stderr
    assert not (dest / "merge-pr").is_symlink()
    assert (dest / "quality-guard").is_symlink()
    assert (dest / "create-pr").is_symlink()


@sem_root
def test_falha_ao_criar_link_sai_1(dest):
    """Thread do Kody na PR #9: `ln` que falha não passa por sucesso."""
    dest.mkdir()
    dest.chmod(0o555)
    try:
        code, out, err = run(dest)
    finally:
        dest.chmod(0o755)
    assert code == 1
    assert err.count("falhou   ") == 3
    assert "criado" not in out


@sem_root
def test_falha_ao_corrigir_link_sai_1(dest):
    dest.mkdir()
    (dest / "merge-pr").symlink_to("/tmp/outro-clone/skills/merge-pr")
    dest.chmod(0o555)
    try:
        code, out, err = run(dest)
    finally:
        dest.chmod(0o755)
    assert code == 1
    assert "falhou   merge-pr: não consegui corrigir" in err
    assert "corrigido" not in out


@sem_root
def test_falha_ao_criar_a_pasta_de_skills_sai_1(dest):
    dest.parent.chmod(0o555)
    try:
        code, out, err = run(dest)
    finally:
        dest.parent.chmod(0o755)
    assert code == 1
    assert "não consegui criar" in err
    assert out == ""


@sem_root
def test_falha_ao_remover_link_sai_1(dest):
    run(dest)
    dest.chmod(0o555)
    try:
        code, out, err = run(dest, "--uninstall")
    finally:
        dest.chmod(0o755)
    assert code == 1
    assert err.count("falhou   ") == 3
    assert "removido" not in out
    assert (dest / "quality-guard").is_symlink()
