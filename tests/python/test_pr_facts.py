"""pr_facts.py com as respostas reais do `gh` gravadas da PR #7 (fixtures/gh_pr7.json).

O `subprocess.run` é trocado por um replay: cada chamada do script ao `gh` tem de bater com uma
gravada, com os mesmos argumentos. Chamada nova ou diferente quebra o teste de propósito.
"""
from __future__ import annotations

import io
import json
import runpy
import subprocess
import sys

import pytest

from conftest import SCRIPTS, fixture_json, load

REPO = "rennanbastosc-source/quality-guard"
SHA = "88e1ca263810bb9c22aed77c670b3b1fa02faccf"


class Gh:
    """Respostas do `gh` por argumentos; os testes editam antes de rodar."""

    def __init__(self):
        self.responses = {tuple(r["args"]): r["stdout"] for r in fixture_json("gh_pr7.json")}
        self.calls: list[tuple[str, ...]] = []

    def key(self, fragment: str) -> tuple[str, ...]:
        found = [k for k in self.responses if fragment in " ".join(k)]
        assert len(found) == 1, f"{fragment!r} casa com {len(found)} gravações"
        return found[0]

    def get(self, fragment: str):
        return json.loads(self.responses[self.key(fragment)])

    def set(self, fragment: str, value) -> None:
        self.responses[self.key(fragment)] = value if isinstance(value, str) else json.dumps(value)

    def threads(self) -> list[dict]:
        return self.get("graphql")["data"]["repository"]["pullRequest"]["reviewThreads"]["nodes"]

    def set_threads(self, nodes: list[dict]) -> None:
        self.set("graphql", {"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": nodes}}}}})

    def __call__(self, args, **kwargs):
        assert args[0] == "gh", args
        assert kwargs["encoding"] == "utf-8"
        key = tuple(args[1:])
        self.calls.append(key)
        if key not in self.responses:
            return subprocess.CompletedProcess(args, 1, "", f"sem gravação para: {' '.join(key)}")
        return subprocess.CompletedProcess(args, 0, self.responses[key], "")


@pytest.fixture
def gh(monkeypatch):
    fake = Gh()
    monkeypatch.setattr(subprocess, "run", fake)
    return fake


@pytest.fixture
def facts(gh, monkeypatch, capsys):
    pf = load("pr_facts")

    def run(*argv: str) -> dict:
        monkeypatch.setattr(sys, "argv", ["pr_facts.py", *argv])
        pf.main()
        return json.loads(capsys.readouterr().out)

    return lambda *argv: run(*(argv or ("7", "--repo", REPO)))


def test_pr7_gravada_vira_os_fatos_do_pipeline(facts):
    out = facts()
    assert out["repo"] == REPO
    assert out["default_branch"] == "main"
    assert out["pr"] == {
        "number": 7, "title": "feat(plugin): repo vira plugin do Claude Code com quality-guard, create-pr e merge-pr",
        "url": f"https://github.com/{REPO}/pull/7", "state": "MERGED", "draft": False, "base": "main",
        "head": "feat/qdg-003", "head_sha": SHA, "labels": [], "author": "rennanbastosc-source", "fork": False,
    }
    assert out["base_check"] == {"behind": 1, "merge_state": "UNKNOWN", "mergeable": "UNKNOWN"}
    assert out["checks"]["summary"] == {
        "pending": [], "failed": [],
        "passed": ["Kody Code Review", "Tests (ubuntu-latest)", "Tests (windows-latest)"],
    }
    assert out["checks"]["all"][0] == {"name": "Kody Code Review", "kind": "check_run", "app": "kody-ai",
                                       "state": "success"}
    kody = out["kody"]
    assert kody["reviewed"] is True
    assert kody["unresolved"] == []
    assert kody["resolved_count"] == 8
    assert kody["head_committed_at"] == "2026-12-10T05:53:18Z"
    # Três pedidos; só o último (05:53:28) veio depois do commit do head (05:53:18).
    assert [(r["created_at"], r["after_head"], r["force"]) for r in kody["review_requests"]] == [
        ("2026-12-10T05:18:27Z", False, False),
        ("2026-12-10T05:35:03Z", False, False),
        ("2026-12-10T05:53:28Z", True, False),
    ]
    assert len(kody["summaries"]) == 3
    assert kody["summaries"][0]["head"] == "## Revisão de Código Concluída! 🔥"
    assert kody["needs_request"] is False
    assert out["touches"] == {"migration": False, "worker_deploy": False, "vault": False,
                              "only_vault_or_docs": False, "files": 73}


def test_thread_nao_resolvida_do_kody_sai_com_severidade_titulo_e_head(gh, facts):
    nodes = gh.threads()
    nodes[0]["isResolved"] = False                      # criada no 75f67d0, outdated
    nodes[-1]["isResolved"] = False                     # comentário no head
    nodes[-1]["comments"]["nodes"][0]["originalCommit"] = None
    nodes[-1]["comments"]["nodes"][0]["body"] = "sem negrito nem selo de severidade"
    gh.set_threads(nodes)

    unresolved = facts()["kody"]["unresolved"]
    first, last = unresolved
    assert first["severity"] == "high"
    assert first["title"] == "Reuso de $body entre blocos bash separados falha: variável chega vazia"
    assert (first["path"], first["line"], first["outdated"]) == ("skills/create-pr/SKILL.md", 345, True)
    assert (first["on_head"], first["commit"]) == (False, "75f67d0")
    assert last["severity"] == "unknown"
    assert last["title"] == "sem negrito nem selo de severidade"
    assert (last["on_head"], last["commit"], last["line"]) == (True, SHA[:7], 65)


def test_threads_de_outros_autores_ou_sem_comentario_sao_ignoradas(gh, facts):
    nodes = gh.threads()
    humano, sem_autor, vazia = nodes[0], nodes[1], nodes[2]
    humano["comments"]["nodes"][0]["author"] = {"login": "revisor-humano"}
    sem_autor["comments"]["nodes"][0]["author"] = None   # conta apagada
    vazia["comments"]["nodes"] = []
    for t in (humano, sem_autor, vazia):
        t["isResolved"] = False
    gh.set_threads(nodes)
    kody = facts()["kody"]
    assert kody["unresolved"] == []
    assert kody["resolved_count"] == 5


@pytest.mark.parametrize(("conclusion", "status", "reviewed", "needs_request"), [
    ("success", "completed", True, False),
    ("skipped", "completed", False, True),      # pulado não é aprovação: pede revisão
    ("neutral", "completed", False, True),
    (None, "in_progress", False, False),        # em curso: não pede outra (cada pedido é pago)
])
def test_estado_do_check_do_kody_decide_se_precisa_pedir(gh, facts, conclusion, status, reviewed, needs_request):
    runs = gh.get("check-runs")
    runs["check_runs"][0].update(conclusion=conclusion, status=status)
    gh.set("check-runs", runs)
    # Head commitado depois de todos os pedidos: só o check decide.
    commit_key = ("api", f"repos/{REPO}/commits/{SHA}")
    commit = json.loads(gh.responses[commit_key])
    commit["commit"]["committer"]["date"] = "2026-12-10T06:00:00Z"
    gh.responses[commit_key] = json.dumps(commit)
    kody = facts()["kody"]
    assert (kody["reviewed"], kody["needs_request"]) == (reviewed, needs_request)


def test_sem_check_do_kody_um_pedido_depois_do_head_basta(gh, facts):
    runs = gh.get("check-runs")
    runs["check_runs"] = runs["check_runs"][1:]
    gh.set("check-runs", runs)
    kody = facts()["kody"]
    assert kody["check"] is None
    assert kody["reviewed"] is False
    assert kody["needs_request"] is False           # o pedido de 05:53:28 cobre o head


def test_pedido_com_force_e_comentarios_em_varias_paginas(gh, facts):
    pages = gh.get("issues/7/comments")
    pages.append([{"created_at": "2026-12-10T06:10:00Z", "user": {"login": "rennanbastosc-source"},
                   "body": "@kody review --force"}])
    gh.set("issues/7/comments", pages)
    requests = facts()["kody"]["review_requests"]
    assert len(requests) == 4
    assert requests[-1] == {"created_at": "2026-12-10T06:10:00Z", "user": "rennanbastosc-source",
                            "force": True, "after_head": True}


def test_statuses_e_check_runs_entram_no_resumo(gh, facts):
    runs = gh.get("check-runs")
    runs["check_runs"][1].update(conclusion="failure")
    runs["check_runs"][2].update(status="queued", conclusion=None)
    runs["check_runs"].append({"name": "sem app", "status": "completed", "conclusion": "neutral", "app": None})
    gh.set("check-runs", runs)
    gh.set(f"commits/{SHA}/status", {"state": "failure", "statuses": [
        {"context": "ci/legado", "state": "success"},
        {"context": "ci/deploy", "state": "pending"},
        {"context": "ci/erro", "state": "error"},
    ]})
    checks = facts()["checks"]
    assert checks["summary"] == {
        "pending": ["Tests (windows-latest)", "ci/deploy"],
        "failed": ["Tests (ubuntu-latest)", "ci/erro"],
        "passed": ["Kody Code Review", "sem app", "ci/legado"],
    }
    assert {"name": "ci/erro", "kind": "status", "app": None, "state": "failure"} in checks["all"]


@pytest.mark.parametrize(("files", "expected"), [
    (["backend/drizzle/0001.sql"], {"migration": True, "worker_deploy": True, "vault": False, "only_vault_or_docs": False}),
    (["backend/src/db/schema.ts"], {"migration": True, "worker_deploy": True, "vault": False, "only_vault_or_docs": False}),
    (["infra/fly.toml", "README.md"], {"migration": False, "worker_deploy": True, "vault": False, "only_vault_or_docs": False}),
    (["vault/10-Daily/x.md", "docs/a.md"], {"migration": False, "worker_deploy": False, "vault": True, "only_vault_or_docs": True}),
    ([], {"migration": False, "worker_deploy": False, "vault": False, "only_vault_or_docs": False}),
])
def test_touches_classifica_os_arquivos_da_pr(gh, facts, files, expected):
    gh.set("pulls/7/files", "".join(f + "\n" for f in files))
    assert facts()["touches"] == {**expected, "files": len(files)}


def test_sem_numero_nem_repo_usa_a_pr_da_branch_e_o_repo_do_clone(gh, facts):
    gh.responses[("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner")] = REPO + "\n"
    view = gh.key("pr view 7")
    gh.responses[tuple(a for a in view if a != "7")] = gh.responses[view]
    out = facts("--kody-login", "kody-ai")
    assert out["pr"]["number"] == 7
    assert ("pr", "view", "--repo", REPO, "--json", view[-1]) in gh.calls


def test_compare_vazio_deixa_behind_nulo(gh, facts):
    gh.set("/compare/", "")
    assert facts()["base_check"]["behind"] is None


def test_falha_do_gh_vira_json_de_erro_e_saida_1(gh, monkeypatch, capsys):
    gh.responses.clear()
    monkeypatch.setattr(sys, "argv", ["pr_facts.py", "7", "--repo", REPO])
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    with pytest.raises(SystemExit) as exit_:
        runpy.run_path(str(SCRIPTS["pr_facts"]), run_name="__main__")
    assert exit_.value.code == 1
    error = json.loads(capsys.readouterr().out)["error"]
    assert error.startswith("gh pr view 7 --repo rennanbastosc-source/quality-guard")
    assert "sem gravação" in error
