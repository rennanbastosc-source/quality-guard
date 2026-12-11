"""kody_progress.py com a saída real do `kodus pr reviews 7 --json` gravada (fixtures/kodus_pr7.json).

As execuções gravadas, da mais nova para a mais velha: success 05:53:35 (head 88e1ca2, sem
comentário), skipped 05:53:25, success 05:35:23 (2 comentários), skipped 05:35:07 e success
05:18:32 (6 comentários). O monitor de verdade imprimiu "concluído em 3m34s" para a primeira.
"""
from __future__ import annotations

import copy
import json
import re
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
        "stages": [], "stage": "Kody Review Finished", "stageStartedAt": None, "phase": None,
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

PR_VIEW = {"headRefOid": "88e1ca263810bb9c22aed77c670b3b1fa02faccf", "additions": 100, "deletions": 18,
           "changedFiles": 4}


class Kodus:
    """Respostas em fila para `kodus pr reviews`; o `gh` devolve o id do repo e o tamanho do diff."""

    def __init__(self, *answers, pr_view=PR_VIEW, compare="[3, 40]"):
        self.answers = list(answers)
        self.calls = []
        self.gh = {"repo": REPO + "\n", "pr": json.dumps(pr_view) if isinstance(pr_view, dict) else pr_view,
                   "compare": compare, "id": "1481077089\n"}

    def gh_answer(self, cmd):
        if cmd[1] in ("repo", "pr"):
            return self.gh[cmd[1]]
        return self.gh["compare"] if "/compare/" in cmd[2] else self.gh["id"]

    def __call__(self, cmd, check=False, **kwargs):
        assert kwargs["encoding"] == "utf-8"
        self.calls.append(cmd)
        if cmd[0] == "gh":
            out = self.gh_answer(cmd)
            if isinstance(out, Exception):
                raise out
            return subprocess.CompletedProcess(cmd, 0, out, "")
        assert cmd == ["kodus", "pr", "reviews", "7", "--repo-id", "1481077089", "--json", "--limit", "10"]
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
                          "--repo", REPO, "--since", "2026-12-10T05:53:30Z")
    assert code == 0
    # Sem --narrate o agente recebe uma linha só, a do fim: o progresso fica na statusline.
    assert lines == ["[Kody #7] ✅ concluído em 3m34s · commit 88e1ca2 · sem comentário novo · nenhum não resolvido"]
    saved = json.loads(state_file(kp).read_text())
    assert (saved["status"], saved["reviewedSha"][:7]) == ("success", "88e1ca2")
    assert saved["summary"] == "Pronto em 3m34s: nenhum comentário novo, nada pendente."
    assert saved["size"] == {"files": 3, "lines": 40, "kind": "incremental"}   # depois do 92da484 revisado
    assert saved["estimate"]["source"] == "quadro"
    assert "finishedAt" in saved
    assert kp.load_history()[0]["lines"] == 40


def agent_stage(run: dict) -> int:
    return next(i for i, s in enumerate(run["codeReviewTimeline"]) if s["stageName"] == "AgentReviewStage")


def test_narrate_conta_as_fases_e_o_ritmo(kp, monitor, runs, monkeypatch):
    ticks = iter(range(10**6))                              # relógio que anda 5 s a cada leitura
    start = kp.parse_iso("2026-12-10T05:53:40Z")
    monkeypatch.setattr(kp, "now_utc", lambda: start + kp.timedelta(seconds=5 * next(ticks)))
    prep = running(runs[0], (6, "2026-12-10T05:53:40Z"))
    agent = running(runs[0], (agent_stage(runs[0]), "2026-12-10T05:54:00Z"))
    code, lines = monitor(Kodus({"runs": runs[1:]}, {"runs": [prep]}, {"runs": [agent]}, {"runs": [agent]},
                                {"runs": runs}),
                          "--repo", REPO, "--since", "2026-12-10T05:53:30Z", "--narrate", "--heartbeat", "0")
    assert code == 0
    assert lines[0] == "[Kody #7] Pedido feito; esperando o Kody pegar a revisão."
    assert lines[1].startswith("[Kody #7] Começou a revisão. 3 arquivos, 40 linhas (incremental). Preparando o contexto."
                               " Faltam ~8 min · costuma levar 9 min, até 11 min.")
    assert re.fullmatch(r"\[Kody #7\] Preparação levou \d+s\. O agente está lendo o código; é a parte longa\. "
                        r"Faltam ~\d+ min · costuma levar 9 min, até 11 min\.", lines[2])
    assert re.fullmatch(r"\[Kody #7\] \d+s · faltam ~\d+ min · costuma levar 9 min, até 11 min\.", lines[3])
    assert lines[-1].startswith("[Kody #7] ✅ concluído")
    assert len(lines) == 5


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


def test_repo_vem_do_clone_quando_nao_informado(kp, monitor, runs):
    kodus = Kodus({"runs": runs})
    code, _ = monitor(kodus, "--since", SINCE)
    assert code == 0
    assert kodus.calls[0][:3] == ["gh", "repo", "view"]
    assert json.loads(state_file(kp).read_text())["repo"] == REPO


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


def test_falhas_esperam_com_backoff_exponencial_e_jitter(kp, monitor, runs, monkeypatch):
    sleeps = []
    monkeypatch.setattr(kp.time, "sleep", sleeps.append)
    monkeypatch.setattr(kp.random, "uniform", lambda a, b: b)          # jitter no teto
    boom = subprocess.TimeoutExpired(["kodus"], 60)
    code, _ = monitor(Kodus({"runs": runs[1:]}, boom, boom, {"runs": runs}),
                      "--repo", REPO, "--since", "2026-12-10T05:53:30Z", "--interval", "20")
    assert code == 0
    assert sleeps == [30.0, 60.0]                     # 20·1,5 e 40·1,5 (a 1ª resposta é a da partida)


def test_backoff_tem_teto(kp, monkeypatch):
    monkeypatch.setattr(kp.random, "uniform", lambda a, b: b)
    assert kp.backoff(20, 10) == kp.BACKOFF_CAP              # o jitter não passa do teto
    monkeypatch.setattr(kp.random, "uniform", lambda a, b: a)
    assert kp.backoff(20, 10) == kp.BACKOFF_CAP


@pytest.mark.parametrize(("error", "permanent"), [
    (subprocess.CalledProcessError(1, ["kodus"], stderr="HTTP 401: Unauthorized"), True),
    (subprocess.CalledProcessError(1, ["kodus"], stderr="403 Forbidden"), True),
    (subprocess.CalledProcessError(1, ["kodus"], stderr="not logged in"), True),
    (FileNotFoundError("kodus"), True),
    (subprocess.CalledProcessError(1, ["kodus"], stderr="HTTP 502 Bad Gateway"), False),
    (subprocess.CalledProcessError(1, ["kodus"], stderr="HTTP 404: review not found"), False),
    (subprocess.CalledProcessError(1, ["kodus"], stderr="please login again later"), False),
    (subprocess.CalledProcessError(1, ["kodus"], output="403 no stdout", stderr=""), False),
    (subprocess.TimeoutExpired(["kodus"], 60), False),
    (json.JSONDecodeError("x", "y", 0), False),
])
def test_permanent_error(kp, error, permanent):
    assert kp.permanent_error(error) is permanent


def test_erro_permanente_no_laco_sai_4_sem_nova_tentativa(kp, monitor, runs, monkeypatch):
    sleeps = []
    monkeypatch.setattr(kp.time, "sleep", sleeps.append)
    denied = subprocess.CalledProcessError(1, ["kodus"], stderr="HTTP 403: Forbidden\n  at kodus\n")
    code, lines = monitor(Kodus({"runs": runs[1:]}, denied), "--repo", REPO, "--since", "2026-12-10T05:53:30Z")
    assert code == 4
    assert lines == ["KODY_MONITOR_UNAVAILABLE erro permanente: HTTP 403: Forbidden at kodus"]   # uma linha
    assert sleeps == []                               # não tenta de novo


def test_narrate_da_sinal_de_vida_antes_da_primeira_execucao(monitor, runs):
    old = {"runs": runs[1:]}
    code, lines = monitor(Kodus(old, old, old, {"runs": runs}),
                          "--repo", REPO, "--since", "2026-12-10T05:53:30Z", "--narrate", "--heartbeat", "0")
    assert code == 0
    assert lines[0] == "[Kody #7] Pedido feito; esperando o Kody pegar a revisão."
    assert re.fullmatch(r"\[Kody #7\] \d+m?\d*s · Pedido feito; esperando o Kody pegar a revisão\.", lines[1])
    assert lines[-1].startswith("[Kody #7] ✅ concluído")


def test_execucao_como_script_devolve_o_codigo_de_saida(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["kody_progress.py", "7", "--since", "ontem"])
    with pytest.raises(SystemExit) as exit_:
        runpy.run_path(str(SCRIPTS["kody_progress"]), run_name="__main__")
    assert exit_.value.code == 4
    assert capsys.readouterr().out.startswith("KODY_MONITOR_UNAVAILABLE")


# --- tamanho, estimativa e frases --------------------------------------------------------------

@pytest.mark.parametrize(("names", "phase"), [
    ([], None),
    (["FetchChangedFilesStage"], "prep"),
    (["BusinessLogicValidationStage", "AgentReview::generalist"], "analysis"),
    (["BusinessLogicValidationStage", "AgentReviewStage"], "analysis"),
    (["BusinessLogicValidationStage"], "business"),
    (["CreateFileCommentsStage"], "publishing"),
])
def test_phase_of(kp, names, phase):
    assert kp.phase_of(names) == phase


def test_previous_reviewed_ignora_execucoes_sem_commit_e_depois_do_pedido(kp, runs):
    since = kp.parse_iso
    assert kp.previous_reviewed(runs, since("2026-12-10T05:53:30Z")) == runs[2]["reviewedCommitSha"]
    assert kp.previous_reviewed(runs, since("2026-12-10T05:30:00Z")) == runs[4]["reviewedCommitSha"]
    assert kp.previous_reviewed(runs, since("2026-12-10T05:00:00Z")) is None


def size_of(kp, monkeypatch, runs, since, **gh):
    monkeypatch.setattr(subprocess, "run", Kodus({"runs": runs}, **gh))
    return kp.review_size(REPO, 7, runs, kp.parse_iso(since))


def test_review_size_primeira_revisao_usa_a_pr_inteira(kp, monkeypatch, runs):
    assert size_of(kp, monkeypatch, runs, "2026-12-10T05:00:00Z") == {"files": 4, "lines": 118, "kind": "inicial"}


def test_review_size_incremental_usa_o_intervalo_revisado(kp, monkeypatch, runs):
    kodus = Kodus({"runs": runs})
    monkeypatch.setattr(subprocess, "run", kodus)
    size = kp.review_size(REPO, 7, runs, kp.parse_iso("2026-12-10T05:53:30Z"))
    assert size == {"files": 3, "lines": 40, "kind": "incremental"}
    assert kodus.calls[-1][2] == f"repos/{REPO}/compare/{runs[2]['reviewedCommitSha']}...{PR_VIEW['headRefOid']}"


def test_review_size_mesmo_head_ja_revisado_conta_a_pr(kp, monkeypatch, runs):
    view = dict(PR_VIEW, headRefOid=runs[2]["reviewedCommitSha"])
    size = size_of(kp, monkeypatch, runs, "2026-12-10T05:53:30Z", pr_view=view)
    assert size["kind"] == "inicial"


@pytest.mark.parametrize("gh", [
    {"pr_view": subprocess.CalledProcessError(1, ["gh"])},
    {"pr_view": "não é json"},
    {"pr_view": {"additions": 1}},
    {"compare": "[3]"},
])
def test_review_size_sem_resposta_do_github_e_none(kp, monkeypatch, runs, gh):
    assert size_of(kp, monkeypatch, runs, "2026-12-10T05:53:30Z", **gh) is None


@pytest.mark.parametrize(("lines", "bucket"), [(0, 0), (50, 0), (51, 1), (200, 1), (1000, 2), (1001, 3), (10**6, 3)])
def test_bucket_of(kp, lines, bucket):
    assert kp.bucket_of(lines) == bucket


def test_estimate_usa_quadro_historico_ou_geral(kp):
    small = {"files": 2, "lines": 30, "kind": "inicial"}
    assert kp.estimate(None, []) == {"median": 688, "p80": 1149, "n": 74, "source": "geral"}
    assert kp.estimate(small, []) == {"median": 511, "p80": 658, "n": 23, "source": "quadro"}
    few = [{"lines": 10, "secs": 100}] * (kp.HISTORY_MIN - 1)
    assert kp.estimate(small, few)["source"] == "quadro"
    local = [{"lines": 10, "secs": s} for s in (100, 200, 300, 400, 500, 600, 700, 800)]
    local.append({"lines": 5000, "secs": 9999})            # outra faixa não entra
    assert kp.estimate(small, local) == {"median": 450, "p80": 660, "n": 8, "source": "histórico"}


def test_historico_grava_e_ignora_linha_ruim(kp):
    assert kp.load_history() == []
    kp.record_history(40, 300.04)
    with kp.history_path().open("a") as fh:
        fh.write('{"lines": "x", "secs": 1}\n\nnull\n123\n[]\n"texto"\n')
    rows = kp.load_history()
    assert [(r["lines"], r["secs"]) for r in rows] == [(40, 300.0)]
    kp.history_path().write_text("{quebrado")
    assert kp.load_history() == []


def test_historico_sem_permissao_nao_derruba(kp, monkeypatch):
    def boom(*_a, **_k):
        raise PermissionError("ro")
    monkeypatch.setattr(kp.Path, "mkdir", boom)
    kp.record_history(40, 300)                              # não levanta


@pytest.mark.parametrize(("elapsed", "text"), [
    (60, "faltam ~11 min · costuma levar 12 min, até 17 min"),
    (700, "faltam ~1 min · costuma levar 12 min, até 17 min"),
    (800, "passou do típico (12 min), ainda normal até 17 min"),
    (1100, "acima do normal para esse tamanho (costuma acabar até 17 min)"),
])
def test_pace(kp, elapsed, text):
    assert kp.pace(elapsed, {"median": 720, "p80": 1035}) == text


def test_narrator_frases_por_fase(kp):
    t0 = kp.parse_iso("2026-12-10T05:00:00Z")
    at = lambda s: t0 + kp.timedelta(seconds=s)           # noqa: E731
    n = kp.Narrator({"files": 1, "lines": 7, "kind": "inicial"})
    assert n.note() == "Pedido feito; esperando o Kody pegar a revisão."
    n.advance("prep", t0, at(3))
    assert n.note() == "Começou a revisão. 1 arquivo, 7 linhas (inicial). Preparando o contexto."
    n.advance(None, t0, at(10))                             # entre estágios: fica na fase
    assert n.phase == "prep"
    n.advance("analysis", t0, at(20))
    assert n.note() == "Preparação levou 20s. O agente está lendo o código; é a parte longa."
    n.advance("business", t0, at(600))
    assert n.note() == "Conferindo as regras de negócio do repo."
    n.advance("publishing", t0, at(650))
    assert n.analysis_took == 580                           # mediu ao sair da análise, não ao publicar
    assert n.note() == "Análise levou 9m40s. Publicando os comentários."

    direct = kp.Narrator(None)
    direct.advance("analysis", t0, at(5))
    direct.advance("publishing", t0, at(65))
    assert direct.note() == "Análise levou 1m00s. Publicando os comentários."
    assert kp.Narrator(None).note() == "Pedido feito; esperando o Kody pegar a revisão."
    sem_tamanho = kp.Narrator(None)
    sem_tamanho.advance("prep", t0, at(1))
    assert sem_tamanho.note() == "Começou a revisão. Preparando o contexto."
    pulou_preparo = kp.Narrator(None)
    pulou_preparo.phase = "analysis"
    assert pulou_preparo.note() == "O agente está lendo o código; é a parte longa."
    sem_analise = kp.Narrator(None)
    sem_analise.advance("publishing", t0, at(1))
    assert sem_analise.note() == "Publicando os comentários."


@pytest.mark.parametrize(("info", "text"), [
    ({"status": "success", "comments": None, "unresolvedBySeverity": None, "message": ""},
     "Pronto em 1m00s: nenhum comentário novo."),
    ({"status": "success", "comments": 1, "unresolvedBySeverity": {"high": 0}, "message": ""},
     "Pronto em 1m00s: 1 comentário novo, nada pendente."),
    ({"status": "success", "comments": 3, "unresolvedBySeverity": {"high": 1, "low": 2}, "message": ""},
     "Pronto em 1m00s: 3 comentários novos, pendentes: 1 high, 2 low."),
    ({"status": "skipped", "message": ""}, "O Kody pulou a revisão: sem motivo informado."),
    ({"status": "error", "message": "BYOK"}, "A revisão falhou (error): BYOK."),
    ({"status": "error", "message": ""}, "A revisão falhou (error): sem mensagem."),
])
def test_summary_text(kp, info, text):
    assert kp.summary_text(info, 60) == text


def test_estado_da_statusline_durante_a_revisao(kp, monitor, runs):
    agent = running(runs[0], (agent_stage(runs[0]), "2026-12-10T05:54:00Z"))
    seen = []

    class Spy(Kodus):
        def __call__(self, cmd, check=False, **kwargs):
            if cmd[0] == "kodus" and state_file(kp).exists():
                seen.append(json.loads(state_file(kp).read_text()))
            return super().__call__(cmd, check, **kwargs)

    code, lines = monitor(Spy({"runs": [agent]}, {"runs": [agent]}, {"runs": runs}, pr_view="falhou"),
                          "--repo", REPO, "--since", "2026-12-10T05:53:30Z")
    assert code == 0 and len(lines) == 1
    st = seen[-1]
    assert st["phase"] == "analysis"
    assert st["note"] == "O agente está lendo o código; é a parte longa."   # sem preparo visto
    assert st["size"] is None and st["estimate"]["source"] == "geral"
    assert st["pace"].startswith(("faltam", "passou", "acima"))
    assert kp.load_history() == []                         # sem tamanho, não entra no histórico
