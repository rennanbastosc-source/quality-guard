"""kody_progress.py com a saída real do `kodus pr reviews 7 --json` gravada (fixtures/kodus_pr7.json).

As execuções gravadas, da mais nova para a mais velha: success 05:53:35 (head 88e1ca2, sem
comentário), skipped 05:53:25, success 05:35:23 (2 comentários), skipped 05:35:07 e success
05:18:32 (6 comentários). O monitor de verdade imprimiu "concluído em 3m34s" para a primeira.
"""
from __future__ import annotations

import copy
import json
import runpy
import subprocess
import sys

import pytest

from conftest import SCRIPTS, fixture_json, load

REPO = "rennanbastosc-source/quality-guard"
SINCE = "2026-12-10T05:50:00Z"


@pytest.fixture
def kp(monkeypatch, tmp_path):
    module = load("kody_progress")
    monkeypatch.setattr(module, "STATE_DIR", tmp_path / "kody-monitor")
    return module


@pytest.fixture
def runs():
    return fixture_json("kodus_pr7.json")["runs"]


def running(run: dict, *stages: tuple[int, str]) -> dict:
    """Cópia da execução como se estivesse em andamento nos estágios (índice, createdAt) dados."""
    r = copy.deepcopy(run)
    r["automationExecution"]["status"] = "in_progress"
    r["reviewedCommitSha"] = None
    for i, created in stages:
        r["codeReviewTimeline"][i].update(status="in_progress", createdAt=created)
    return r


# --- funções puras --------------------------------------------------------------------------

@pytest.mark.parametrize(("value", "expected"), [
    (None, None), ("", None), ("lixo", None),
    ("2026-12-10T05:53:35.168Z", "2026-12-10T05:53:35.168000Z"),
    ("2026-12-10T02:53:35-03:00", "2026-12-10T05:53:35Z"),
])
def test_parse_iso_e_iso(kp, value, expected):
    parsed = kp.parse_iso(value)
    assert (kp.iso(parsed) if parsed else None) == expected


@pytest.mark.parametrize(("seconds", "text"), [(-5, "0s"), (0, "0s"), (59.9, "59s"), (61, "1m01s"), (214.785, "3m34s")])
def test_fmt_elapsed(kp, seconds, text):
    assert kp.fmt_elapsed(seconds) == text


@pytest.mark.parametrize(("label", "text"), [
    ("ResolveConfigStage", "Resolving Configuration"),
    ("ValidateSuggestionsStage", "Validating Suggestions"),
    ("AggregateResultsStage", "Aggregating Results"),
    ("PrepareSandboxStage", "Prepare sandbox"),
    ("LoadContext", "Load context"),
    ("Stage", "Stage"),
    ("Agent-Based Code Review", "Agent-Based Code Review"),
    ("", ""),
])
def test_humanize(kp, label, text):
    assert kp.humanize(label) == text


def test_stage_label_usa_o_nome_quando_falta_rotulo(kp):
    assert kp.stage_label({"stageName": "ValidateNewCommitsStage", "stageLabel": None}) == "Validate new commits"
    assert kp.stage_label({}) == ""


@pytest.mark.parametrize(("sev", "text"), [
    (None, ""), ({}, ""),
    ({"critical": 0, "high": 0}, " · nenhum não resolvido"),
    ({"critical": 1, "high": 0, "low": 2}, " · não resolvidos: 1 critical, 2 low"),
])
def test_severity_text(kp, sev, text):
    assert kp.severity_text(sev) == text


def test_pick_run_escolhe_a_mais_recente_desde_o_pedido(kp, runs):
    since = kp.parse_iso
    assert kp.pick_run(runs, since("2026-12-10T05:50:00Z")) is runs[0]
    assert kp.pick_run(runs, since("2026-12-10T05:30:00Z")) is runs[0]
    assert kp.pick_run(runs[2:], since("2026-12-10T05:30:00Z")) is runs[2]
    assert kp.pick_run(runs, since("2026-12-10T06:00:00Z")) is None
    sem_execucao = [{"automationExecution": None}, {}]
    assert kp.pick_run(sem_execucao, since("2026-12-10T00:00:00Z")) is None


def test_describe_execucoes_gravadas(kp, runs):
    done = kp.describe(runs[0])
    assert done == {
        "status": "success", "startedAt": "2026-12-10T05:53:35.168Z", "updatedAt": "2026-12-10T05:57:09.953Z",
        "stages": [], "stage": "Kody Review Finished", "stageStartedAt": None,
        "message": "Kody review passed · Human approval required. Automatic approval is disabled.",
        "reviewedSha": "88e1ca263810bb9c22aed77c670b3b1fa02faccf", "comments": None,
        "unresolvedBySeverity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
    }
    assert kp.describe(runs[2])["comments"] == 2
    assert kp.describe(runs[4])["comments"] == 6
    assert kp.describe(runs[1])["message"].startswith("Automated Review is disabled")


def test_describe_em_andamento_ordena_estagios_paralelos(kp, runs):
    r = running(runs[0], (5, "2026-12-10T05:54:10Z"), (1, "2026-12-10T05:54:00Z"))
    info = kp.describe(r)
    first, second = r["codeReviewTimeline"][1], r["codeReviewTimeline"][5]
    assert info["status"] == "in_progress"
    assert info["stages"] == [kp.stage_label(first), kp.stage_label(second)]
    assert info["stage"] == kp.stage_label(second)
    assert info["stageStartedAt"] == "2026-12-10T05:54:10Z"


def test_describe_execucao_vazia(kp):
    info = kp.describe({"automationExecution": {"errorMessage": " falhou "}})
    assert (info["status"], info["stage"], info["message"], info["comments"]) == ("unknown", "", "falhou", None)


def test_state_grava_atomico_e_some_se_interrompido(kp):
    started = kp.parse_iso(SINCE)
    state = kp.State(REPO, 7, started)
    state.write(stage="x")
    saved = json.loads(state.path.read_text())
    assert state.path.name == "rennanbastosc-source-quality-guard-7.json"
    assert (saved["requestedAt"], saved["status"], saved["stage"]) == ("2026-12-10T05:50:00Z", "waiting", "x")
    assert "heartbeat" in saved
    assert not state.path.with_suffix(".tmp").exists()
    state.drop_if_unfinished()
    assert not state.path.exists()

    final = kp.State(REPO, 8, started)
    final.write()
    final.final = True
    final.drop_if_unfinished()
    assert final.path.exists()


# --- o laço do monitor ----------------------------------------------------------------------

class Kodus:
    """Respostas em fila para `kodus pr reviews`; o `gh` devolve o id do repo."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, cmd, check=False, **kwargs):
        assert kwargs["encoding"] == "utf-8"
        self.calls.append(cmd)
        if cmd[0] == "gh":
            out = REPO + "\n" if cmd[1] == "repo" else "1481077089\n"
            return subprocess.CompletedProcess(cmd, 0, out, "")
        assert cmd == ["kodus", "pr", "reviews", "7", "--repo-id", "1481077089", "--json", "--limit", "5"]
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return subprocess.CompletedProcess(cmd, 0, answer if isinstance(answer, str) else json.dumps(answer), "")


@pytest.fixture
def monitor(kp, monkeypatch, capsys):
    exits = []
    monkeypatch.setattr(kp.time, "sleep", lambda _s: None)
    monkeypatch.setattr(kp.atexit, "register", exits.append)
    monkeypatch.setattr(kp.signal, "signal", lambda *_a: None)

    def run(kodus: Kodus, *extra: str) -> tuple[int, list[str]]:
        monkeypatch.setattr(subprocess, "run", kodus)
        monkeypatch.setattr(sys, "argv", ["kody_progress.py", "7", *extra])
        code = kp.main()
        for callback in exits:       # o que o atexit faria ao sair
            callback()
        return code, capsys.readouterr().out.splitlines()

    return run


def state_file(kp):
    return kp.STATE_DIR / "rennanbastosc-source-quality-guard-7.json"


def test_espera_acompanha_e_conclui_como_o_monitor_real(kp, monitor, runs):
    old = {"runs": runs[1:]}                                # nada desde o pedido ainda
    stage = running(runs[0], (6, "2026-12-10T05:54:00Z"))
    code, lines = monitor(Kodus(old, old, {"runs": [stage]}, {"runs": [stage]}, {"runs": runs}),
                          "--repo", REPO, "--since", "2026-12-10T05:53:30Z", "--heartbeat", "9999")
    assert code == 0
    label = kp.stage_label(stage["codeReviewTimeline"][6])
    assert lines[0] == f"[Kody #7] monitor ligado · {REPO} · aguardando o Kody começar"
    assert lines[1].startswith(f"[Kody #7] {label} · ")
    assert len(lines) == 3                                 # mesmo estágio de novo não repete
    assert lines[2] == "[Kody #7] ✅ concluído em 3m34s · commit 88e1ca2 · sem comentário novo · nenhum não resolvido"
    saved = json.loads(state_file(kp).read_text())
    assert (saved["status"], saved["reviewedSha"][:7]) == ("success", "88e1ca2")
    assert "finishedAt" in saved


def test_heartbeat_repete_o_estagio_com_ainda_em(kp, monitor, runs):
    stage = running(runs[0], (6, "2026-12-10T05:54:00Z"))
    code, lines = monitor(Kodus({"runs": [stage]}, {"runs": [stage]}, {"runs": [stage]}, {"runs": runs}),
                          "--repo", REPO, "--since", "2026-12-10T05:53:30Z", "--heartbeat", "0")
    assert code == 0
    assert lines[2].startswith("[Kody #7] ainda em ")


def test_conclusao_com_comentarios(monitor, runs):
    code, lines = monitor(Kodus({"runs": runs[2:]}), "--repo", REPO, "--since", "2026-12-10T05:35:20Z")
    assert code == 0
    assert lines[-1] == ("[Kody #7] ✅ concluído em 17m03s · commit 92da484 · 2 comentário(s) novo(s)"
                         " · nenhum não resolvido")


def test_revisao_pulada_sai_2_com_a_mensagem(kp, monitor, runs):
    code, lines = monitor(Kodus({"runs": runs[1:]}), "--repo", REPO, "--since", "2026-12-10T05:53:20Z")
    assert code == 2
    assert lines[-1] == ("[Kody #7] ⛔ pulado em 5s · Automated Review is disabled — Enable "
                         "'Automated Code Review' in General Settings")
    assert state_file(kp).exists()


def test_erro_do_kody_sai_1(monitor, runs):
    failed = copy.deepcopy(runs[0])
    failed["automationExecution"].update(status="error", errorMessage=None)
    failed["codeReviewTimeline"][-1]["message"] = ""
    code, lines = monitor(Kodus({"runs": [failed]}), "--repo", REPO, "--since", SINCE)
    assert code == 1
    assert lines[-1] == "[Kody #7] ❌ error em 3m34s · sem mensagem"


def test_timeout_sai_3_e_apaga_a_ampulheta(kp, monitor, runs):
    code, lines = monitor(Kodus({"runs": runs}), "--repo", REPO, "--since", SINCE, "--timeout", "0")
    assert code == 3
    assert lines[-1] == "[Kody #7] ⏱ timeout de 0s sem fim da revisão"
    assert not state_file(kp).exists()


def test_since_padrao_e_dois_minutos_atras(kp, monitor, runs, monkeypatch):
    monkeypatch.setattr(kp, "now_utc", lambda: kp.parse_iso("2026-12-10T05:55:00Z"))
    code, _ = monitor(Kodus({"runs": runs}), "--repo", REPO)
    assert code == 0                                       # 05:53:35 ≥ 05:53:00
    assert json.loads(state_file(kp).read_text())["requestedAt"] == "2026-12-10T05:53:00Z"


def test_repo_vem_do_clone_quando_nao_informado(monitor, runs):
    kodus = Kodus({"runs": runs})
    code, lines = monitor(kodus, "--since", SINCE)
    assert code == 0
    assert kodus.calls[0][:3] == ["gh", "repo", "view"]
    assert REPO in lines[0]


def test_since_invalido_sai_4(monitor):
    code, lines = monitor(Kodus({"runs": []}), "--since", "ontem")
    assert code == 4
    assert lines == ["KODY_MONITOR_UNAVAILABLE --since inválido: ontem"]


@pytest.mark.parametrize("error", [
    subprocess.CalledProcessError(1, ["kodus"], stderr="not logged in\n"),
    FileNotFoundError("kodus"),
])
def test_cli_indisponivel_na_partida_sai_4(kp, monitor, error):
    code, lines = monitor(Kodus(error), "--repo", REPO, "--since", SINCE)
    assert code == 4
    assert lines[0].startswith("KODY_MONITOR_UNAVAILABLE ")
    assert "not logged in" in lines[0] or "kodus" in lines[0]
    assert not state_file(kp).exists()


def test_tres_falhas_seguidas_no_laco_sai_4(monitor, runs):
    boom = subprocess.TimeoutExpired(["kodus"], 60)
    code, lines = monitor(Kodus({"runs": runs[1:]}, boom, "não é json", boom),
                          "--repo", REPO, "--since", SINCE)
    assert code == 4
    assert lines[-1].startswith("KODY_MONITOR_UNAVAILABLE 3 consultas seguidas falharam")


def test_falha_isolada_no_laco_nao_derruba(monitor, runs):
    boom = subprocess.TimeoutExpired(["kodus"], 60)
    code, _ = monitor(Kodus({"runs": runs[1:]}, boom, boom, {"runs": runs}),
                      "--repo", REPO, "--since", SINCE)
    assert code == 0


def test_execucao_como_script_devolve_o_codigo_de_saida(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["kody_progress.py", "7", "--since", "ontem"])
    with pytest.raises(SystemExit) as exit_:
        runpy.run_path(str(SCRIPTS["kody_progress"]), run_name="__main__")
    assert exit_.value.code == 4
    assert capsys.readouterr().out.startswith("KODY_MONITOR_UNAVAILABLE")
