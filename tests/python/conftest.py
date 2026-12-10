"""Infra comum dos testes dos scripts Python do plugin (skills/*/scripts).

Os scripts não são pacote: rodam soltos, chamados pelo hook e pelas skills. Aqui eles são
carregados pelo caminho, como o Claude Code faz, e cada teste ganha um módulo novo.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SCRIPTS = {
    "commit_reminder": ROOT / "skills/quality-guard/scripts/commit_reminder.py",
    "pr_facts": ROOT / "skills/merge-pr/scripts/pr_facts.py",
    "kody_progress": ROOT / "skills/merge-pr/scripts/kody_progress.py",
}


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"qg_{name}", SCRIPTS[name])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def fixture_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch, tmp_path_factory):
    """Git dos testes sem a config da máquina (mnemonicPrefix, hooks, assinatura…) e com autor."""
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(home / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for var in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(var, "Teste")
    for var in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(var, "teste@example.com")


class Repo:
    def __init__(self, path: Path):
        self.path = path
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.path), *args], check=True,
                              capture_output=True, text=True).stdout

    def write(self, rel: str, text: str = "x\n") -> Path:
        p = self.path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def commit_all(self, msg: str = "base") -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)


@pytest.fixture
def make_repo(tmp_path):
    counter = iter(range(100))

    def factory(name: str | None = None) -> Repo:
        path = tmp_path / (name or f"repo{next(counter)}")
        path.mkdir()
        return Repo(path)

    return factory
