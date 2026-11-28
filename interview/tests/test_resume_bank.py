import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

from interview_coach.flow_12_resume_bank import (
    BACKGROUNDS,
    DIFFICULTIES,
    MIN_QUESTIONS_PER_DOMAIN,
    REQUIRED_TEXT_FIELDS,
    default_bank_dir,
    load_bank,
    validate_bank_dir,
    validate_question_dict,
)

APP_DIR = Path(__file__).resolve().parents[1]
EXPECTED_DOMAINS = {
    "cpp_systems",
    "cuda_gpu",
    "llm_serving_hpc",
    "backend_rag",
    "radar_tracking",
    "rlvr_grpo",
    "robot_learning",
    "fdv_deepdir",
    "archimind",
    "oss_foundations",
    "core_ml",
    "recruiter_curveballs",
}


@pytest.fixture(scope="module")
def bank():
    return load_bank(validate=True)


def test_all_twelve_domains_present(bank) -> None:
    assert set(bank.domains) == EXPECTED_DOMAINS


@pytest.mark.parametrize("domain_id", sorted(EXPECTED_DOMAINS))
def test_every_domain_has_at_least_25_valid_questions(bank, domain_id: str) -> None:
    questions = bank.domains[domain_id].questions
    assert len(questions) >= MIN_QUESTIONS_PER_DOMAIN, f"{domain_id} has {len(questions)}"


def test_total_is_at_least_300(bank) -> None:
    assert len(bank.by_id) >= 300


def test_schema_integrity_is_100_percent() -> None:
    assert validate_bank_dir() == []


def test_every_question_has_every_schema_field_populated(bank) -> None:
    for question in bank.questions:
        for name in REQUIRED_TEXT_FIELDS:
            assert getattr(question, name).strip(), f"{question.id}.{name} empty"
        assert question.difficulty in DIFFICULTIES
        assert question.interviewer_background in BACKGROUNDS
        assert question.red_flags_to_avoid
        assert question.anchor_id in bank.anchors
        assert question.target_anchor == bank.anchors[question.anchor_id].label


def test_question_ids_and_texts_are_unique(bank) -> None:
    ids = [q.id for q in bank.questions]
    assert len(ids) == len(set(ids))
    texts = Counter(" ".join(q.question.lower().split()) for q in bank.questions)
    assert [t for t, n in texts.items() if n > 1] == []


@pytest.mark.parametrize("domain_id", sorted(EXPECTED_DOMAINS))
def test_each_domain_spans_difficulty_ladder_and_backgrounds(bank, domain_id: str) -> None:
    questions = bank.domains[domain_id].questions
    difficulties = {q.difficulty for q in questions}
    assert {"basic", "intermediate", "adversarial"} <= difficulties, difficulties
    # the curveball domain is recruiter/hiring-manager by design; every other domain mixes 3+
    minimum_backgrounds = 2 if domain_id == "recruiter_curveballs" else 3
    assert len({q.interviewer_background for q in questions}) >= minimum_backgrounds


def test_past_traps_are_explicitly_flagged(bank) -> None:
    cpp_flags = " ".join(
        f for q in bank.domains["cpp_systems"].questions for f in q.red_flags_to_avoid
    )
    cuda_flags = " ".join(
        f for q in bank.domains["cuda_gpu"].questions for f in q.red_flags_to_avoid
    )
    assert "RAII" in cpp_flags and "unique_ptr" in cpp_flags and "noexcept" in cpp_flags
    assert "CNN" in cuda_flags and "kernel" in cuda_flags


def test_validator_catches_broken_question() -> None:
    broken = {
        "id": "x-1",
        "domain": "cpp_systems",
        "difficulty": "expert",
        "interviewer_background": "alien",
        "question": "",
        "red_flags_to_avoid": [],
    }
    problems = validate_question_dict(broken, anchors={})
    joined = " ".join(problems)
    assert "difficulty" in joined and "interviewer_background" in joined
    assert "red_flags_to_avoid" in joined and "question" in joined and "anchor_id" in joined


def test_validator_flags_domain_below_minimum(tmp_path: Path) -> None:
    source = default_bank_dir()
    index = json.loads((source / "index.json").read_text())
    first = index["domains"][0]
    payload = json.loads((source / first["file"]).read_text())
    payload["questions"] = payload["questions"][:3]
    first["question_count"] = 3
    index["total_questions"] = sum(d["question_count"] for d in index["domains"])
    for entry in index["domains"]:
        data = payload if entry is first else json.loads((source / entry["file"]).read_text())
        (tmp_path / entry["file"]).write_text(json.dumps(data))
    (tmp_path / "index.json").write_text(json.dumps(index))
    problems = validate_bank_dir(tmp_path)
    assert any("only 3 questions" in p for p in problems)


def test_committed_json_matches_source_modules(tmp_path: Path, monkeypatch) -> None:
    """data/resume_bank must be regenerated whenever bank_source/ changes."""
    # load by path: an unrelated top-level `scripts` package may exist on sys.path
    spec = importlib.util.spec_from_file_location(
        "build_resume_bank", APP_DIR / "scripts" / "build_resume_bank.py"
    )
    assert spec and spec.loader
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)

    monkeypatch.setattr(builder, "OUT_DIR", tmp_path)
    builder.build()
    for path in sorted(tmp_path.glob("*.json")):
        committed = default_bank_dir() / path.name
        assert committed.exists(), f"{path.name} not committed"
        assert json.loads(committed.read_text()) == json.loads(path.read_text()), (
            f"{path.name} is stale - run: python3 interview/scripts/build_resume_bank.py"
        )
