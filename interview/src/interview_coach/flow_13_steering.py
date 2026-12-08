"""Steering Mode: personas, answer evaluation (accuracy + steering), progress & spaced repetition.

Everything here is local and stdlib-only so it starts instantly and works offline.
An optional Gemini deep-grade can be layered on top (see `LLMSteeringGrader`).
"""

from __future__ import annotations

import json
import logging
import os
import random
import re
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from interview_coach.flow_12_resume_bank import BankQuestion, ResumeBank

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- personas


@dataclass(frozen=True)
class Persona:
    key: str
    label: str
    backgrounds: tuple[str, ...]
    default_domains: tuple[str, ...]
    framing: str


PERSONAS: dict[str, Persona] = {
    "recruiter": Persona(
        "recruiter",
        "Non-ML Recruiter",
        ("recruiter", "hiring_manager"),
        (),
        "Non-technical. Wants a crisp story, one number, zero jargon. Will ask vague questions.",
    ),
    "hiring_manager": Persona(
        "hiring_manager",
        "Product / Hiring Manager",
        ("hiring_manager", "recruiter"),
        (),
        "Cares about impact, ownership and judgment. Translate depth into outcomes.",
    ),
    "swe": Persona(
        "swe",
        "Generalist Backend SWE",
        ("generalist_swe",),
        (),
        "Strong engineer outside ML. Probes fundamentals, APIs, data structures, testing.",
    ),
    "ml_researcher": Persona(
        "ml_researcher",
        "ML Researcher",
        ("ml_researcher",),
        (),
        "Probes math, mechanisms, baselines and whether your claims are actually novel.",
    ),
    "principal": Persona(
        "principal",
        "Strict C++/CUDA Principal",
        ("systems_principal",),
        ("cpp_systems", "cuda_gpu"),
        "Zero tolerance for hand-waving on memory, concurrency, GPUs. Pushes until you break.",
    ),
}

PRIORITY_DOMAINS = ("cpp_systems", "cuda_gpu")

# --------------------------------------------------------------------------- text utils

_STOP = set(
    """a an the and or but if then so of to in on at by for with from as is are was were be
    been being it its this that these those there here which who whom what when where why how
    i me my we our you your they them their he she his her not no yes do does did done can
    could would should will just than too very also more most less least into over under about
    after before because while each every all any some such only own same other both few much
    many one two three use used using make made get got like via per across within without
    exactly really actually basically simply part whole way ways thing things""".split()
)
_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#./_^%-]*")


def _norm(text: str) -> str:
    return text.lower().replace("→", "->").replace("\u2019", "'")


def _tokens(text: str) -> list[str]:
    return [t.strip(".,;:()'\"") for t in _TOKEN.findall(_norm(text))]


def _is_technical(token: str) -> bool:
    return bool(re.search(r"[0-9_+#/^%]", token)) or len(token) >= 9


def key_terms(text: str, limit: int = 14) -> list[str]:
    """Salient terms of a model answer: numbers/identifiers first, then long content words."""
    seen: dict[str, int] = {}
    for position, token in enumerate(_tokens(text)):
        token = token.rstrip(".-")
        if len(token) < 3 or token in _STOP or token in seen:
            continue
        seen[token] = position
    ranked = sorted(seen, key=lambda t: (not _is_technical(t), -len(t), seen[t]))
    return ranked[:limit]


def _term_hit(term: str, answer_norm: str, answer_tokens: set[str]) -> bool:
    if term in answer_tokens:
        return True
    # loose stem match for plain words: "quantized" ~ "quantization", "allocates" ~ "allocation"
    if term.isalpha() and len(term) >= 6:
        stem = term[: max(5, len(term) - 3)]
        return any(tok.startswith(stem) for tok in answer_tokens)
    return term in answer_norm


# --------------------------------------------------------------------------- trap detectors

_NEGATION = re.compile(
    r"\b(not|never|no|isn't|aren't|wasn't|don't|doesn't|didn't|nor|instead of|rather than|"
    r"myth|misconception|wrong|false)\b|n't\b",
    re.IGNORECASE,
)
_SENTENCE_END = re.compile(r"[.!?;](?=\s|$)|\n")  # "1.5 GB" / "2.1e-11" are not boundaries


@dataclass(frozen=True)
class Trap:
    pattern: re.Pattern[str]
    message: str
    domains: tuple[str, ...] = ()  # empty == applies everywhere
    unless: re.Pattern[str] | None = None  # extra per-trap exemption (sentence-level)

    def fires(self, answer: str) -> bool:
        for match in self.pattern.finditer(answer):
            boundaries = [m.end() for m in _SENTENCE_END.finditer(answer, 0, match.start())]
            sentence_start = boundaries[-1] if boundaries else 0
            # A correct candidate often *names* the trap to refute it ("unique_ptr is NOT
            # ref-counted", "it isn't 3,125x"): only a negation inside the matched claim or
            # just before it counts - "...the function never throws" is still the wrong claim.
            window = answer[max(sentence_start, match.start() - 30) : match.end()]
            if _NEGATION.search(window):
                continue
            if self.unless is not None:
                end = _SENTENCE_END.search(answer, match.end())
                sentence = answer[sentence_start : end.start() if end else len(answer)]
                if self.unless.search(sentence):
                    continue
            return True
        return False


def _trap(regex: str, message: str, *domains: str, unless: str | None = None) -> Trap:
    flags = re.IGNORECASE | re.DOTALL
    return Trap(
        re.compile(regex, flags),
        message,
        domains,
        re.compile(unless, re.IGNORECASE) if unless else None,
    )


TRAPS: tuple[Trap, ...] = (
    _trap(
        r"unique_ptr[^.]{0,80}(reference[- ]?count|ref[- ]?count|shared ownership)",
        "unique_ptr is NOT reference counted - it is exclusive, move-only ownership.",
    ),
    _trap(
        r"raii\s+(is|means|=)\s+(just\s+)?(a\s+|using\s+)?smart[- ]pointers?",
        "RAII is scope-bound resource lifetime (ctor acquires, dtor releases), not 'smart pointers'.",  # noqa: E501
    ),
    _trap(
        r"noexcept[^.]{0,80}(compiler (checks|verifies|enforces)|compile[- ]time error|can be caught|catch it)",  # noqa: E501
        "noexcept is not checked - throwing from it calls std::terminate.",
    ),
    _trap(
        r"std::move[^.]{0,40}(moves|copies|transfers) (the )?(memory|bytes|data)\b",
        "std::move is only a cast to an rvalue reference - it moves nothing itself.",
    ),
    _trap(
        r"volatile[^.]{0,60}(thread[- ]?safe|atomic|synchroni[sz])",
        "volatile gives no thread-safety or atomicity in C++ - use std::atomic / mutex.",
    ),
    _trap(
        r"(cuda|gpu)\s+kernel[^.]{0,50}(convolution|filter|weights? matrix|learned weights)",
        "A CUDA kernel is a GPU function launched over a grid - not a CNN convolution filter.",
        "cuda_gpu",
        "core_ml",
        "cpp_systems",
        "fdv_deepdir",
    ),
    _trap(
        r"__syncthreads[^.]{0,80}(all blocks|across blocks|whole grid|entire grid|every block|all threads in the grid)",  # noqa: E501
        "__syncthreads() only synchronizes threads within ONE block.",
    ),
    _trap(
        r"warp[^.]{0,30}(is|=)\s+(a\s+)?(thread )?block\b",
        "A warp is 32 threads executing in lockstep; a block is a larger programmer-defined group.",
    ),
    _trap(
        r"3,?125\s*x",
        "The Blelloch span reduction is 1,562x (depth 2*ceil(log2 N)=32), not 3,125x.",
    ),
    _trap(
        r"(tmlr|manuscript|paper|preprint)s?[^.]{0,40}(was |is |got |been )?(accepted|published)(?! nowhere)",  # noqa: E501
        "Your TMLR paper is under review and the radar/robotics manuscripts are drafts - never say accepted/published.",  # noqa: E501
        "rlvr_grpo",
        "radar_tracking",
        "robot_learning",
        "oss_foundations",
        "recruiter_curveballs",
    ),
    _trap(
        r"(on[- ]road|real[- ]world (road|drive|fleet)|in real cars|road[- ]tested)[^.]{0,80}(75\.4|75\.5|99\.98|0\.24)",  # noqa: E501
        "The CFAR/ghost numbers come from a SIMULATED host harness - don't claim on-road results.",
    ),
    _trap(
        r"(real|physical) (robot|arm|hardware)[^.]{0,60}1002",
        "1002/1002 is PyBullet simulation - there is only one physical push (~13 mm).",
    ),
    _trap(
        r"(sota|state[- ]of[- ]the[- ]art)[^.]{0,60}(axiom|gsm8k|boxed)",
        "Axiom's scores are a small-sample smoke suite - never SOTA / GSM8K-full.",
    ),
    _trap(
        r"(?<![0-9])25\s*ms[^.]{0,40}(action[- ]?chunk|smolvla|vla)",
        "SmolVLA ran ~285 ms per action chunk - 25 ms was the target, not the result.",
        unless=r"\b(target|budget|goal|aim|requirement|<=|under)\b",
    ),
    _trap(
        r"merged[^.]{0,40}(pytorch|tensorflow|llama\.cpp|vllm|onnx ?runtime)",
        "Only scikit-learn #33390 is a verified merged PR.",
    ),
    _trap(
        r"\bgguf\b[^.]{0,30}(is|=)\s+(a\s+)?quantization (algorithm|method)",
        "GGUF is a file format; AWQ is the quantization method.",
    ),
)


def detect_traps(answer: str, domain: str) -> list[str]:
    hits: list[str] = []
    for trap in TRAPS:
        if trap.domains and domain not in trap.domains:
            continue
        if trap.fires(answer):
            hits.append(trap.message)
    return hits


# --------------------------------------------------------------------------- evaluation

_BRIDGES = (
    "at aptiv",
    "in my work",
    "for example",
    "e.g.",
    "which is exactly",
    "that's exactly",
    "that is exactly",
    "which is why",
    "that's why",
    "that is why",
    "same idea",
    "same principle",
    "same pattern",
    "same discipline",
    "same recipe",
    "in fdv",
    "in archimind",
    "in axiom",
    "in aegis",
    "in practice",
    "concretely",
    "my strongest",
    "my best example",
    "proof:",
)
_FIRST_PERSON_BRIDGE = re.compile(
    r"\b(my|i(?:'ve)?\s+(?:built|used|wrote|shipped|cut|proved|designed|architected|chose|added|"
    r"replaced|rewrote|measured|benchmarked|fixed|ran|did|keep|put|made|found|took|got|"
    r"documented|report|fine-tuned|implemented|re-architected)|we\s+(?:cut|used|got|did|ran|saw|"
    r"scheduled|built|offloaded))\b"
)


def _kw_in(keyword: str, norm: str) -> bool:
    """Keyword match with a left word boundary (stems like 'quantiz' may continue); short
    keywords (<= 4 chars, e.g. 'pi', 'f1', 't2') must also end on a boundary."""
    right = r"(?![a-z0-9])" if len(keyword) <= 4 else ""
    return re.search(r"(?<![a-z0-9])" + re.escape(keyword) + right, norm) is not None


def _has_bridge(norm: str) -> bool:
    return any(b in norm for b in _BRIDGES) or bool(_FIRST_PERSON_BRIDGE.search(norm))


_EVASIVE_OPENERS = ("great question", "it depends", "good question", "that's a tough one", "well,")


@dataclass
class SteeringResult:
    question_id: str
    technical_accuracy: int
    steering_control: int
    combined: int
    matched_terms: list[str]
    missed_terms: list[str]
    anchor_hits: list[str]
    traps_triggered: list[str]
    feedback: list[str]
    word_count: int
    grader: str = "local"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class SteeringEvaluator:
    """Scores an answer on Technical Accuracy (0-5) and Steering Control (0-5)."""

    def __init__(self, bank: ResumeBank) -> None:
        self._bank = bank

    def evaluate(self, question: BankQuestion, answer: str) -> SteeringResult:
        answer = answer.strip()
        norm = _norm(answer)
        tokens = set(_tokens(answer))
        words = answer.split()
        feedback: list[str] = []

        # ---- technical accuracy: coverage of the model answer's salient terms, minus traps
        terms = key_terms(question.direct_answer_30s)
        matched = [t for t in terms if _term_hit(t, norm, tokens)]
        missed = [t for t in terms if t not in matched]
        coverage = len(matched) / max(1, len(terms))
        accuracy = 0.0
        for threshold, score in ((0.55, 5), (0.42, 4), (0.30, 3), (0.18, 2), (0.07, 1)):
            if coverage >= threshold:
                accuracy = score
                break
        traps = detect_traps(answer, question.domain)
        accuracy = max(0.0, accuracy - 1.5 * len(traps))
        if not words:
            accuracy = 0.0

        # ---- steering control
        anchor = self._bank.anchors.get(question.anchor_id)
        question_norm = _norm(question.question)
        anchor_hits = []
        if anchor:
            # Credit only anchor terms the candidate introduced (echoing the question isn't).
            anchor_hits = [
                kw for kw in anchor.keywords if _kw_in(kw, norm) and not _kw_in(kw, question_norm)
            ]
        anchor_numbers = [kw for kw in anchor_hits if re.search(r"\d", kw)]
        bridge = _has_bridge(norm)
        # 0 none | 1 named the anchor | 2 cited its metric (or 3+ signature terms) | 3 + bridge
        landing = 0
        if anchor_hits:
            landing = 2 if (anchor_numbers or len(set(anchor_hits)) >= 3) else 1
            if bridge:
                landing += 1

        opening = " ".join(words[:35])
        opening_norm, opening_tokens = _norm(opening), set(_tokens(opening))
        opening_hits = sum(1 for t in terms if _term_hit(t, opening_norm, opening_tokens))
        evasive = any(norm.startswith(op) for op in _EVASIVE_OPENERS)
        directness = 2 if opening_hits >= 2 else (1 if opening_hits == 1 else 0)
        if evasive:
            directness = max(0, directness - 1)

        n = len(words)
        well_paced = 30 <= n <= 150
        steering = max(0, min(5, directness + landing - (0 if well_paced else 1)))
        if not words:
            steering = 0

        # ---- feedback
        if directness < 2:
            feedback.append(
                "Lead with the direct answer: the first sentence should define/answer, "
                "using the core terms (" + ", ".join(terms[:4]) + ")."
            )
        if evasive:
            feedback.append(
                "Drop the stalling opener ('great question', 'it depends') - start with substance."
            )
        if landing == 0:
            feedback.append(
                f"No steering pivot detected. Land on your anchor: {question.target_anchor}."
            )
        elif not anchor_numbers:
            numbers = ", ".join(
                k for k in (anchor.keywords if anchor else ()) if re.search(r"[0-9]", k)
            )
            feedback.append(
                "Pivot started but weak - cite the anchor's concrete number"
                + (f" ({numbers[:80]})." if numbers else ".")
            )
        if n < 30:
            feedback.append(f"Too short ({n} words). A 20-30 s answer is ~60-90 words.")
        elif n > 150:
            feedback.append(
                f"Too long ({n} words) - that's a monologue. Cut to ~60-90 words and let them ask."
            )
        if landing and not bridge:
            feedback.append(
                "Use an explicit bridge phrase ('At Aptiv I...', 'That's exactly why in fdv...')."
            )
        for trap in traps:
            feedback.append("RED FLAG: " + trap)
        if missed and accuracy < 4:
            feedback.append("Missing key technical terms: " + ", ".join(missed[:6]) + ".")
        if not feedback:
            feedback.append("Clean: direct, accurate, and steered. Now nail the follow-up.")

        acc_int, steer_int = round(accuracy), int(steering)
        combined = max(1, min(5, round(0.55 * acc_int + 0.45 * steer_int)))
        return SteeringResult(
            question_id=question.id,
            technical_accuracy=acc_int,
            steering_control=steer_int,
            combined=combined,
            matched_terms=matched,
            missed_terms=missed,
            anchor_hits=anchor_hits,
            traps_triggered=traps,
            feedback=feedback,
            word_count=n,
        )

    def evaluate_followup(self, question: BankQuestion, answer: str) -> tuple[int, list[str]]:
        """Accuracy-only score (0-5) of a follow-up answer against the knockout answer."""
        terms = key_terms(question.knockout_answer)
        norm, tokens = _norm(answer), set(_tokens(answer))
        missed = [t for t in terms if not _term_hit(t, norm, tokens)]
        coverage = 1 - len(missed) / max(1, len(terms))
        score = next(
            (
                s
                for th, s in ((0.55, 5), (0.42, 4), (0.30, 3), (0.18, 2), (0.07, 1))
                if coverage >= th
            ),
            0,
        )
        score = max(0, score - 2 * len(detect_traps(answer, question.domain)))
        return score, missed


class LLMSteeringGrader:
    """Optional Gemini deep-grade. Falls back to the local evaluator on any failure."""

    def __init__(
        self, local: SteeringEvaluator, api_key: str | None = None, model: str | None = None
    ) -> None:
        self._local = local
        self._api_key = api_key or os.getenv("GEMINI_API_KEY")
        self._model = model or os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite-preview")
        self._client = None

    @property
    def available(self) -> bool:
        return bool(self._api_key)

    def evaluate(self, question: BankQuestion, answer: str) -> SteeringResult:
        local = self._local.evaluate(question, answer)
        if not self.available:
            return local
        try:
            if self._client is None:
                from google import genai  # lazy: keeps Steering Mode startup instant

                self._client = genai.Client(api_key=self._api_key)
            prompt = (
                "Grade this interview answer. Return JSON only: "
                '{"technical_accuracy":0-5,"steering_control":0-5,"feedback":["..."]}.\n'
                "Technical accuracy: correct and complete vs the reference; penalize these traps: "
                f"{list(question.red_flags_to_avoid)}.\n"
                "Steering control: answered directly in the first sentence, then pivoted to the "
                f"anchor '{question.target_anchor}' with a concrete number, in ~60-90 words.\n"
                f"QUESTION: {question.question}\nREFERENCE: {question.direct_answer_30s}\n"
                f"IDEAL PIVOT: {question.steering_pivot}\nANSWER: {answer}"
            )
            response = self._client.models.generate_content(model=self._model, contents=prompt)
            text = response.text or ""
            payload = json.loads(text[text.find("{") : text.rfind("}") + 1])
            acc = max(0, min(5, int(payload["technical_accuracy"])))
            steer = max(0, min(5, int(payload["steering_control"])))
            if local.traps_triggered:  # deterministic trap checks always win
                acc = min(acc, local.technical_accuracy)
            local.technical_accuracy, local.steering_control = acc, steer
            local.combined = max(1, min(5, round(0.55 * acc + 0.45 * steer)))
            local.feedback = [str(f) for f in payload.get("feedback", [])][:6] + [
                "RED FLAG: " + t for t in local.traps_triggered
            ]
            local.grader = "gemini"
        except Exception:  # pragma: no cover - network path
            logger.exception("Gemini grading failed; using local grade.")
        return local


# --------------------------------------------------------------------------- progress / SRS


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class ItemProgress:
    attempts: int = 0
    last_accuracy: int = 0
    last_steering: int = 0
    last_combined: int = 0
    best_combined: int = 0
    easiness: float = 2.5
    repetition_count: int = 0
    interval_days: int = 0
    due_at: str = ""
    last_seen: str = ""
    history: list[dict[str, object]] = field(default_factory=list)


def default_progress_path() -> Path:
    env = os.getenv("STEERING_PROGRESS_PATH")
    if env:
        return Path(env)
    storage = Path(
        os.getenv("INTERVIEW_STORAGE_DIR", Path(__file__).resolve().parents[2] / "storage")
    )
    return storage / "steering_progress.json"


class ProgressStore:
    """Local JSON progress file with SM-2-style spaced repetition (atomic writes)."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_progress_path()
        self.items: dict[str, ItemProgress] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self.items = {qid: ItemProgress(**data) for qid, data in raw.get("items", {}).items()}
        except (json.JSONDecodeError, TypeError) as error:
            backup = self.path.with_suffix(".corrupt.json")
            self.path.replace(backup)
            logger.warning("Progress file unreadable (%s); moved to %s", error, backup)
            self.items = {}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "items": {qid: asdict(p) for qid, p in self.items.items()}}
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".steering-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=1)
        os.replace(tmp, self.path)

    def record(
        self, question: BankQuestion, result: SteeringResult, now: datetime | None = None
    ) -> ItemProgress:
        now = now or _utc_now()
        item = self.items.setdefault(question.id, ItemProgress())
        score = result.combined
        # SM-2-style schedule (mirrors flow_07_scheduler, without the pydantic dependency)
        if score <= 2:
            item.repetition_count, interval = 0, 1
        elif score == 3:
            item.repetition_count, interval = max(1, item.repetition_count), 2
        elif item.repetition_count == 0:
            item.repetition_count, interval = 1, 1
        elif item.repetition_count == 1:
            item.repetition_count, interval = 2, 3
        else:
            item.repetition_count += 1
            interval = max(4, round(max(item.interval_days, 3) * max(1.35, item.easiness - 0.1)))
        # Missed C++20/CUDA fundamentals come back tomorrow, no matter how well you steered.
        if question.domain in PRIORITY_DOMAINS and result.technical_accuracy <= 3:
            interval = 1
            item.repetition_count = 0
        item.easiness = max(
            1.3, round(item.easiness + 0.1 - (5 - score) * (0.08 + (5 - score) * 0.02), 2)
        )
        item.interval_days = interval
        item.attempts += 1
        item.last_accuracy = result.technical_accuracy
        item.last_steering = result.steering_control
        item.last_combined = score
        item.best_combined = max(item.best_combined, score)
        item.last_seen = now.isoformat()
        item.due_at = (now + timedelta(days=interval)).isoformat()
        item.history = (
            [
                *item.history,
                {
                    "at": now.isoformat(),
                    "accuracy": result.technical_accuracy,
                    "steering": result.steering_control,
                    "traps": len(result.traps_triggered),
                },
            ]
        )[-10:]
        self.save()
        return item

    def is_due(self, question_id: str, now: datetime | None = None) -> bool:
        item = self.items.get(question_id)
        if not item or not item.due_at:
            return False
        return datetime.fromisoformat(item.due_at) <= (now or _utc_now())

    def weak_spots(self, bank: ResumeBank, now: datetime | None = None) -> dict[str, object]:
        now = now or _utc_now()
        per_domain = []
        for domain in bank.domains.values():
            seen = [self.items[q.id] for q in domain.questions if q.id in self.items]
            due = sum(1 for q in domain.questions if self.is_due(q.id, now))
            per_domain.append(
                {
                    "domain": domain.id,
                    "title": domain.title,
                    "attempted": len(seen),
                    "total": len(domain.questions),
                    "avg_accuracy": round(sum(s.last_accuracy for s in seen) / len(seen), 2)
                    if seen
                    else None,
                    "avg_steering": round(sum(s.last_steering for s in seen) / len(seen), 2)
                    if seen
                    else None,
                    "due": due,
                    "priority": domain.priority,
                }
            )
        worst = sorted(
            ((qid, p) for qid, p in self.items.items() if qid in bank.by_id),
            key=lambda pair: (
                pair[1].last_combined,
                -bank.domains[bank.by_id[pair[0]].domain].priority,
            ),
        )[:8]
        return {
            "domains": per_domain,
            "weakest_questions": [
                {
                    "id": qid,
                    "question": bank.by_id[qid].question,
                    "accuracy": p.last_accuracy,
                    "steering": p.last_steering,
                    "due_at": p.due_at,
                }
                for qid, p in worst
            ],
        }


# --------------------------------------------------------------------------- session


class SteeringSession:
    """Picks questions: due weak spots first (C++/CUDA boosted), then unseen, persona-aware."""

    def __init__(
        self,
        bank: ResumeBank,
        progress: ProgressStore | None = None,
        evaluator: SteeringEvaluator | None = None,
        seed: int | None = None,
    ) -> None:
        self.bank = bank
        self.progress = progress or ProgressStore()
        self.evaluator = evaluator or SteeringEvaluator(bank)
        self._rng = random.Random(seed)
        self._recent: list[str] = []

    def candidates(self, persona: Persona, domain: str | None) -> list[BankQuestion]:
        domains = [domain] if domain else (list(persona.default_domains) or list(self.bank.domains))
        return [
            q for d in domains if d in self.bank.domains for q in self.bank.domains[d].questions
        ]

    def next_question(
        self,
        persona_key: str = "swe",
        domain: str | None = None,
        curveball: bool = False,
        now: datetime | None = None,
        *,
        prefer_ids: frozenset[str] = frozenset(),
    ) -> BankQuestion:
        persona = PERSONAS[persona_key]
        now = now or _utc_now()
        pool = self.candidates(persona, domain)
        if not pool:
            raise ValueError(f"No questions for domain={domain!r}")
        fresh = [q for q in pool if q.id not in self._recent[-5:]] or pool

        def matches(q: BankQuestion) -> bool:
            return q.interviewer_background in persona.backgrounds

        off_angle = curveball and self._rng.random() < 0.4
        if off_angle:
            styled = [q for q in fresh if not matches(q) or q.difficulty == "adversarial"] or fresh
        else:
            styled = [q for q in fresh if matches(q)] or fresh

        def urgency(q: BankQuestion) -> float:
            weight = self.bank.domains[q.domain].priority
            item = self.progress.items.get(q.id)
            if item is None:
                return 1.0 * weight
            if not self.progress.is_due(q.id, now):
                return 0.05
            return (6 - item.last_combined) * weight + (1.5 if item.last_accuracy <= 2 else 0)

        due = [q for q in styled if self.progress.is_due(q.id, now)]
        if due:
            ranked = sorted(due, key=lambda q: (urgency(q), q.id in prefer_ids), reverse=True)
            choice = ranked[0] if self._rng.random() < 0.7 else self._rng.choice(ranked[:4])
        else:
            unseen = [q for q in styled if q.id not in self.progress.items]
            bucket = unseen or styled
            weights = [urgency(q) for q in bucket]
            choice = self._rng.choices(bucket, weights=weights, k=1)[0]
        self._recent.append(choice.id)
        return choice

    def submit(
        self,
        question: BankQuestion,
        answer: str,
        grader: SteeringEvaluator | LLMSteeringGrader | None = None,
        now: datetime | None = None,
    ) -> SteeringResult:
        result = (grader or self.evaluator).evaluate(question, answer)
        self.progress.record(question, result, now=now)
        return result
