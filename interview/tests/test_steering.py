import itertools
import json
from datetime import datetime, timedelta, timezone

import pytest

from interview_coach.flow_12_resume_bank import load_bank
from interview_coach.flow_13_steering import (
    PERSONAS,
    ProgressStore,
    SteeringEvaluator,
    SteeringSession,
    detect_traps,
)
from interview_coach.flow_14_steering_cli import main as cli_main

NOW = datetime(2026, 11, 28, 9, 0, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def bank():
    return load_bank()


@pytest.fixture
def session(bank, tmp_path):
    return SteeringSession(bank, ProgressStore(tmp_path / "progress.json"), seed=7)


def ideal(q) -> str:
    return q.direct_answer_30s + " " + q.steering_pivot


# ----------------------------------------------------------------- evaluator


def test_ideal_answers_score_high_on_both_axes(bank) -> None:
    evaluator = SteeringEvaluator(bank)
    results = [evaluator.evaluate(q, ideal(q)) for q in bank.questions]
    assert all(r.technical_accuracy >= 4 for r in results)
    assert sum(r.steering_control >= 4 for r in results) / len(results) >= 0.95
    assert not [r.question_id for r in results if r.traps_triggered]


def test_evasive_answer_scores_zero(bank) -> None:
    q = bank.by_id["cuda_gpu-001"]
    r = SteeringEvaluator(bank).evaluate(
        q, "Great question, it depends on a lot of factors really."
    )
    assert r.technical_accuracy <= 1 and r.steering_control == 0
    assert any("stalling" in f for f in r.feedback)


def test_correct_but_unsteered_answer_loses_steering_points(bank) -> None:
    evaluator = SteeringEvaluator(bank)
    q = bank.by_id["cpp_systems-001"]
    plain = evaluator.evaluate(q, q.direct_answer_30s)
    steered = evaluator.evaluate(q, ideal(q))
    assert plain.technical_accuracy >= 4
    assert steered.steering_control > plain.steering_control


def test_echoing_the_question_is_not_steering(bank) -> None:
    q = bank.by_id["rlvr_grpo-002"]  # question mentions GRPO; repeating it must not count
    r = SteeringEvaluator(bank).evaluate(q, "GRPO GRPO advantage computation for GRPO.")
    assert "grpo" not in r.anchor_hits


@pytest.mark.parametrize(
    ("domain", "answer"),
    [
        ("cuda_gpu", "A CUDA kernel is basically a convolution filter of learned weights."),
        ("cpp_systems", "RAII is just smart pointers."),
        ("cpp_systems", "unique_ptr uses reference counting so copies share the object."),
        ("cpp_systems", "noexcept means the compiler checks that the function never throws."),
        ("cuda_gpu", "__syncthreads() synchronizes all blocks across the whole grid."),
        ("rlvr_grpo", "My TMLR paper was accepted in October."),
        ("robot_learning", "On the real robot arm we hit 1002/1002."),
    ],
)
def test_known_traps_are_detected(domain: str, answer: str) -> None:
    assert detect_traps(answer, domain)


def test_refuting_a_trap_is_not_penalized() -> None:
    assert not detect_traps("unique_ptr is not reference counted - it is move-only.", "cpp_systems")
    assert not detect_traps(
        "A CUDA kernel is not a convolution filter; it's a GPU function.", "cuda_gpu"
    )


def test_trap_costs_accuracy_points(bank) -> None:
    evaluator = SteeringEvaluator(bank)
    q = bank.by_id["cuda_gpu-001"]
    clean = evaluator.evaluate(q, ideal(q))
    trapped = evaluator.evaluate(
        q, ideal(q) + " So a CUDA kernel is a convolution filter of weights."
    )
    assert trapped.technical_accuracy < clean.technical_accuracy
    assert any(f.startswith("RED FLAG") for f in trapped.feedback)


def test_followup_scored_against_knockout(bank) -> None:
    evaluator = SteeringEvaluator(bank)
    q = bank.by_id["llm_serving_hpc-003"]
    good, _ = evaluator.evaluate_followup(q, q.knockout_answer)
    bad, missed = evaluator.evaluate_followup(q, "Not sure.")
    assert good >= 4 and bad <= 1 and missed


# ----------------------------------------------------------------- progress / SRS


def test_missed_cpp_fundamental_is_due_tomorrow(bank, session) -> None:
    q = bank.by_id["cpp_systems-004"]  # noexcept
    session.submit(q, "noexcept is a keyword about exceptions I think.", now=NOW)
    item = session.progress.items[q.id]
    assert item.interval_days == 1
    assert datetime.fromisoformat(item.due_at) == NOW + timedelta(days=1)


def test_strong_answer_is_deferred(bank, session) -> None:
    q = bank.by_id["archimind-001"]
    for day in range(3):
        session.submit(q, ideal(q), now=NOW + timedelta(days=day * 5))
    assert session.progress.items[q.id].interval_days >= 3


def test_progress_persists_and_survives_corruption(bank, tmp_path) -> None:
    path = tmp_path / "p.json"
    store = ProgressStore(path)
    q = bank.by_id["core_ml-001"]
    SteeringSession(bank, store).submit(q, ideal(q), now=NOW)
    assert q.id in ProgressStore(path).items
    path.write_text("{not json")
    assert ProgressStore(path).items == {}
    assert (tmp_path / "p.corrupt.json").exists()


def test_due_weak_cpp_cuda_questions_are_asked_first(bank, session) -> None:
    weak = bank.by_id["cuda_gpu-005"]
    session.submit(weak, "no idea", now=NOW)
    for q in bank.domains["cuda_gpu"].questions[:6]:
        if q.id != weak.id:
            session.submit(q, ideal(q), now=NOW)
    later = NOW + timedelta(days=2)
    picks = [session.next_question("principal", "cuda_gpu", now=later).id for _ in range(3)]
    assert weak.id in picks


def test_persona_filters_backgrounds(bank, session) -> None:
    for _ in range(15):
        q = session.next_question("recruiter", None, now=NOW)
        assert q.interviewer_background in PERSONAS["recruiter"].backgrounds


def test_principal_defaults_to_cpp_and_cuda(bank, session) -> None:
    domains = {session.next_question("principal", None, now=NOW).domain for _ in range(20)}
    assert domains <= {"cpp_systems", "cuda_gpu"}


def test_curveball_mode_mixes_off_angle_questions(bank, session) -> None:
    picks = [session.next_question("recruiter", None, curveball=True, now=NOW) for _ in range(40)]
    assert any(
        q.interviewer_background not in PERSONAS["recruiter"].backgrounds
        or q.difficulty == "adversarial"
        for q in picks
    )


def test_no_immediate_repeats(bank, session) -> None:
    ids = [session.next_question("swe", "backend_rag", now=NOW).id for _ in range(6)]
    assert all(a != b for a, b in itertools.pairwise(ids))


def test_weak_spot_report_shape(bank, session) -> None:
    q = bank.by_id["cpp_systems-002"]
    session.submit(q, "shared_ptr is fine", now=NOW)
    report = session.progress.weak_spots(bank, now=NOW)
    row = next(r for r in report["domains"] if r["domain"] == "cpp_systems")
    assert row["attempted"] == 1 and row["total"] >= 25
    assert report["weakest_questions"][0]["id"] == q.id


# ----------------------------------------------------------------- CLI end-to-end


def test_cli_list_and_validate(capsys) -> None:
    assert cli_main(["--validate"]) == 0
    assert cli_main(["--list"]) == 0
    out = capsys.readouterr().out
    assert "OK: bank schema valid" in out and "TOTAL" in out


def test_cli_one_shot_grade_writes_progress(bank, tmp_path, capsys) -> None:
    q = bank.by_id["cuda_gpu-001"]
    progress = tmp_path / "cli.json"
    code = cli_main(["--question-id", q.id, "--answer", ideal(q), "--progress", str(progress)])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["technical_accuracy"] >= 4 and payload["steering_control"] >= 4
    assert q.id in json.loads(progress.read_text())["items"]


def test_cli_interactive_session_end_to_end(bank, tmp_path, monkeypatch, capsys) -> None:
    """Drive the full Steering Mode loop: question -> answer -> scores -> follow-up -> stats."""
    feed = iter(
        [
            "A CUDA kernel is a __global__ function launched over a grid of thread blocks.",
            "",  # end of answer
            "It uses CPUID and falls back to AVX2.",
            "",  # end of follow-up
            "/quit",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda *_: next(feed))
    code = cli_main(
        [
            "-p",
            "principal",
            "-d",
            "cuda_gpu",
            "--seed",
            "1",
            "--progress",
            str(tmp_path / "e2e.json"),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "Technical Accuracy" in out and "Steering Control" in out
    assert "Steering pivot" in out and "Knockout answer" in out
    assert "cuda_gpu" in out  # stats table printed at the end
    assert json.loads((tmp_path / "e2e.json").read_text())["items"]


def test_cli_rejects_unknown_domain(capsys) -> None:
    assert cli_main(["--domain", "nope", "--list"]) == 2
