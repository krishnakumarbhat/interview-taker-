"""Resume-grounded question bank: loading + schema validation (stdlib only, fast import)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DIFFICULTIES = ("basic", "intermediate", "senior", "adversarial")
BACKGROUNDS = (
    "recruiter",
    "generalist_swe",
    "ml_researcher",
    "systems_principal",
    "hiring_manager",
)
REQUIRED_TEXT_FIELDS = (
    "id",
    "domain",
    "difficulty",
    "interviewer_background",
    "question",
    "what_they_really_test",
    "direct_answer_30s",
    "steering_pivot",
    "target_anchor",
    "anchor_id",
    "invited_followup",
    "knockout_answer",
)
MIN_QUESTIONS_PER_DOMAIN = 25


def default_bank_dir() -> Path:
    env = os.getenv("RESUME_BANK_DIR")
    if env:
        return Path(env)
    # src/interview_coach/<this> -> parents[3] is the repo root (interview-taker-/)
    return Path(__file__).resolve().parents[3] / "data" / "resume_bank"


@dataclass(frozen=True)
class Anchor:
    anchor_id: str
    label: str
    proof: str
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class BankQuestion:
    id: str
    domain: str
    difficulty: str
    interviewer_background: str
    question: str
    what_they_really_test: str
    direct_answer_30s: str
    steering_pivot: str
    target_anchor: str
    anchor_id: str
    invited_followup: str
    knockout_answer: str
    red_flags_to_avoid: tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> BankQuestion:
        return cls(
            **{name: str(data[name]) for name in REQUIRED_TEXT_FIELDS},
            red_flags_to_avoid=tuple(str(flag) for flag in data["red_flags_to_avoid"]),  # type: ignore[union-attr]
        )


@dataclass(frozen=True)
class BankDomain:
    id: str
    title: str
    priority: float
    core_traps: tuple[str, ...]
    questions: tuple[BankQuestion, ...]


@dataclass
class ResumeBank:
    domains: dict[str, BankDomain]
    anchors: dict[str, Anchor]
    by_id: dict[str, BankQuestion] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.by_id = {q.id: q for d in self.domains.values() for q in d.questions}

    @property
    def questions(self) -> list[BankQuestion]:
        return list(self.by_id.values())

    def counts(self) -> dict[str, int]:
        return {domain_id: len(d.questions) for domain_id, d in self.domains.items()}


class BankValidationError(ValueError):
    pass


def validate_question_dict(data: dict[str, object], anchors: dict[str, object]) -> list[str]:
    """Return a list of schema problems for one question (empty list == valid)."""
    problems: list[str] = []
    qid = str(data.get("id", "<missing id>"))
    for name in REQUIRED_TEXT_FIELDS:
        value = data.get(name)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{qid}: field '{name}' missing or empty")
    if data.get("difficulty") not in DIFFICULTIES:
        problems.append(f"{qid}: bad difficulty {data.get('difficulty')!r}")
    if data.get("interviewer_background") not in BACKGROUNDS:
        problems.append(f"{qid}: bad interviewer_background {data.get('interviewer_background')!r}")
    flags = data.get("red_flags_to_avoid")
    if not isinstance(flags, list) or not flags or not all(isinstance(f, str) and f for f in flags):
        problems.append(f"{qid}: red_flags_to_avoid must be a non-empty list of strings")
    if data.get("anchor_id") not in anchors:
        problems.append(f"{qid}: anchor_id {data.get('anchor_id')!r} not in index anchors")
    return problems


def validate_bank_dir(bank_dir: Path | None = None) -> list[str]:
    """Full integrity check of the on-disk bank. Returns all problems found."""
    bank_dir = bank_dir or default_bank_dir()
    problems: list[str] = []
    index_path = bank_dir / "index.json"
    if not index_path.exists():
        return [f"missing {index_path}"]
    index = json.loads(index_path.read_text(encoding="utf-8"))
    anchors = index.get("anchors", {})
    seen_ids: set[str] = set()
    seen_questions: set[str] = set()
    total = 0
    for entry in index.get("domains", []):
        path = bank_dir / entry["file"]
        if not path.exists():
            problems.append(f"missing domain file {path.name}")
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        questions = payload.get("questions", [])
        if payload.get("domain") != entry["id"]:
            problems.append(f"{path.name}: domain id mismatch")
        if len(questions) != entry["question_count"]:
            problems.append(
                f"{path.name}: index count {entry['question_count']} != {len(questions)}"
            )
        if len(questions) < MIN_QUESTIONS_PER_DOMAIN:
            problems.append(
                f"{entry['id']}: only {len(questions)} questions (< {MIN_QUESTIONS_PER_DOMAIN})"
            )
        for question in questions:
            problems.extend(validate_question_dict(question, anchors))
            if question.get("domain") != entry["id"]:
                problems.append(f"{question.get('id')}: domain field != {entry['id']}")
            qid = str(question.get("id"))
            if qid in seen_ids:
                problems.append(f"duplicate id {qid}")
            seen_ids.add(qid)
            normalized = " ".join(str(question.get("question", "")).lower().split())
            if normalized in seen_questions:
                problems.append(f"duplicate question text: {normalized[:60]}")
            seen_questions.add(normalized)
        total += len(questions)
    if index.get("total_questions") != total:
        problems.append(f"index total {index.get('total_questions')} != {total}")
    return problems


@lru_cache(maxsize=4)
def _load_cached(bank_dir_str: str, mtime_key: float) -> ResumeBank:
    bank_dir = Path(bank_dir_str)
    index = json.loads((bank_dir / "index.json").read_text(encoding="utf-8"))
    anchors = {
        anchor_id: Anchor(
            anchor_id=anchor_id,
            label=str(raw["label"]),
            proof=str(raw["proof"]),
            keywords=tuple(str(k).lower() for k in raw["keywords"]),
        )
        for anchor_id, raw in index["anchors"].items()
    }
    domains: dict[str, BankDomain] = {}
    for entry in index["domains"]:
        payload = json.loads((bank_dir / entry["file"]).read_text(encoding="utf-8"))
        domains[entry["id"]] = BankDomain(
            id=entry["id"],
            title=str(payload["title"]),
            priority=float(payload.get("priority", 1.0)),
            core_traps=tuple(payload.get("core_traps", [])),
            questions=tuple(BankQuestion.from_dict(q) for q in payload["questions"]),
        )
    return ResumeBank(domains=domains, anchors=anchors)


def load_bank(bank_dir: Path | None = None, validate: bool = False) -> ResumeBank:
    """Load (and memoize) the bank. Re-reads automatically if index.json changes."""
    bank_dir = (bank_dir or default_bank_dir()).resolve()
    if validate:
        problems = validate_bank_dir(bank_dir)
        if problems:
            raise BankValidationError("; ".join(problems[:10]))
    mtime = (bank_dir / "index.json").stat().st_mtime
    return _load_cached(str(bank_dir), mtime)
