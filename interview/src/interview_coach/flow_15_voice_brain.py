"""Conversational interviewer brain for the voice interview (stdlib only).

Turns candidate utterances (already transcribed) into interviewer replies:
  * opens with a greeting and a bank question (spaced-repetition aware),
  * understands spoken commands - "ask me about CUDA", "repeat", "skip", "how did I do",
    "let me think", "end the interview",
  * grades answers locally (Technical Accuracy / Steering Control), reacts like a human,
    asks a candidate-dependent probe once, then moves on,
  * keeps short fragments ("so, um...") as part of the same answer instead of grading them.

Both the local GPU pipeline and the Gemini Live bridge use `TopicResolver` and the grading
helpers here, so the two modes score answers identically.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from typing import Protocol

from interview_coach.flow_12_resume_bank import BankQuestion, ResumeBank
from interview_coach.flow_13_steering import PERSONAS, SteeringResult, SteeringSession

# ----------------------------------------------------------------------------- intents

_TOPIC_ALIASES: dict[str, tuple[str, ...]] = {
    "cpp_systems": (
        "c++",
        "cpp",
        "c plus plus",
        "raii",
        "smart pointer",
        "unique_ptr",
        "move semantic",
        "noexcept",
        "templates",
        "memory model",
        "systems programming",
        "modern c",
    ),
    "cuda_gpu": (
        "cuda",
        "gpu",
        "kernel",
        "warp",
        "nvidia",
        "shared memory",
        "parallel programming",
        "cuda kernels",
        "tensor core",
        "triton",
    ),
    "llm_serving_hpc": (
        "llm serving",
        "inference",
        "kv cache",
        "quantization",
        "vllm",
        "llama.cpp",
        "slurm",
        "hpc",
        "serving",
        "aptiv",
        "large language model",
    ),
    "backend_rag": (
        "backend",
        "rag",
        "retrieval",
        "vector database",
        "api",
        "chroma",
        "embedding",
        "system design",
        "database",
        "flask",
        "fastapi",
    ),
    "radar_tracking": (
        "radar",
        "tracking",
        "kalman",
        "cfar",
        "hungarian",
        "sensor fusion",
        "automotive",
        "tracker",
        "multipath",
        "ghost",
    ),
    "rlvr_grpo": (
        "rl",
        "reinforcement learning",
        "grpo",
        "rlvr",
        "ppo",
        "reward",
        "policy gradient",
        "axiom",
        "fine tuning",
        "fine-tuning",
    ),
    "robot_learning": (
        "robot",
        "robotics",
        "aegis",
        "vla",
        "smolvla",
        "manipulation",
        "registration",
        "control",
    ),
    "fdv_deepdir": (
        "fdv",
        "file search",
        "semantic search",
        "deepdir",
        "onnx",
        "mobileclip",
        "tokenizer",
        "c++20 project",
    ),
    "archimind": (
        "archimind",
        "hackathon",
        "tree-sitter",
        "tree sitter",
        "code graph",
        "architecture diagram",
        "cpg",
    ),
    "oss_foundations": (
        "open source",
        "oss",
        "scikit",
        "sklearn",
        "pull request",
        "contribution",
        "github",
    ),
    "core_ml": (
        "machine learning",
        "deep learning",
        "ml basics",
        "math",
        "statistics",
        "probability",
        "linear algebra",
        "transformer",
        "attention",
        "backprop",
        "optimization",
        "neural network",
    ),
    "recruiter_curveballs": (
        "hr",
        "behavioral",
        "behavioural",
        "recruiter",
        "salary",
        "why should we",
        "tell me about yourself",
        "strengths",
        "weakness",
        "career",
        "soft skill",
        "culture",
    ),
}

_TOPIC_TRIGGER = re.compile(
    r"\b(?:"
    r"ask(?:\s+me)?(?:\s+(?:a|some|more|few|a\s+few))?(?:\s+questions?)?\s+"
    r"(?:about|on|based\s+on|related\s+to|around|regarding|from|in)"
    r"|let'?s\s+(?:talk|focus|move|switch|go|do)(?:\s+(?:on|to|over\s+to))?(?:\s+about)?"
    r"|(?:switch|move|change|go)(?:\s+over)?\s+to"
    r"|focus\s+on|quiz\s+me\s+on|test\s+me\s+on|grill\s+me\s+on"
    r"|i\s+(?:want|would\s+like|'d\s+like)\s+(?:to\s+(?:do|practice|talk\s+about)\s+)?"
    r"(?:some\s+)?(?:questions?\s+)?(?:on|about)"
    r"|can\s+we\s+(?:do|talk\s+about|cover)"
    r"|how\s+about|what\s+about|questions?\s+(?:on|about)"
    r")\s+(?P<topic>.+)$",
    re.IGNORECASE,
)
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "end",
        re.compile(
            r"\b(end|stop|finish|wrap up|conclude|terminate)\b.{0,20}\b(interview|session|call|"
            r"here|now|it)\b|\b(that'?s all|i'?m done|let'?s stop|goodbye|bye)\b",
            re.I,
        ),
    ),
    (
        "repeat",
        re.compile(
            r"\b(repeat|say (?:that|it) again|come again|pardon|didn'?t (?:catch|hear)|"
            r"one more time)\b",
            re.I,
        ),
    ),
    (
        "clarify",
        re.compile(
            r"\b(what do you mean|can you (?:clarify|rephrase|explain the question)|"
            r"rephrase|not sure what you(?:'re| are) asking|clarify)\b",
            re.I,
        ),
    ),
    (
        "skip",
        re.compile(
            r"\b(skip|next question|pass|move on|another question|different question|"
            r"i don'?t know this one)\b",
            re.I,
        ),
    ),
    (
        "feedback",
        re.compile(
            r"\b(how did i do|how was (?:that|my answer)|feedback|my score|"
            r"how am i doing|rate (?:my|that))\b",
            re.I,
        ),
    ),
    (
        "think",
        re.compile(
            r"^\W*(let me think|give me a (?:second|sec|moment|minute)|hold on|"
            r"one (?:second|sec|moment)|hmm+|um+|uh+)\W*$",
            re.I,
        ),
    ),
    ("hint", re.compile(r"\b(give me a hint|any hints?|can i get a hint)\b", re.I)),
)


@dataclass(frozen=True)
class Intent:
    kind: str  # answer | end | repeat | clarify | skip | feedback | think | hint | topic
    topic: str = ""


def parse_intent(text: str) -> Intent:
    cleaned = " ".join(text.strip().split())
    if not cleaned:
        return Intent("think")
    words = cleaned.split()
    match = _TOPIC_TRIGGER.search(cleaned)
    # Commands are short; a 60-word answer that happens to contain "move on" is still an answer.
    # ...and come first: "okay, ask me about X" yes; "...so let's talk about divergence" no.
    if match and len(words) <= 22 and len(cleaned[: match.start()].split()) <= 3:
        topic = match.group("topic").strip(" .?!,")
        topic = re.sub(r"^(?:the|some|a|my|your)\s+", "", topic, flags=re.I)
        topic = re.sub(
            r"\s+(?:questions?|topics?|stuff|things|please|instead|now|then)\W*$",
            "",
            topic,
            flags=re.I,
        )
        if topic:
            return Intent("topic", topic)
    if len(words) <= 14:
        for kind, pattern in _PATTERNS:
            if pattern.search(cleaned):
                return Intent(kind)
    return Intent("answer")


# ----------------------------------------------------------------------------- topics


@dataclass(frozen=True)
class TopicFocus:
    label: str
    domain: str | None = None
    question_ids: tuple[str, ...] = ()  # a free-text topic narrowed to matching questions


SPOKEN_DOMAIN: dict[str, str] = {
    "cpp_systems": "C++ and systems",
    "cuda_gpu": "CUDA and GPUs",
    "llm_serving_hpc": "LLM serving and HPC",
    "backend_rag": "backend and RAG",
    "radar_tracking": "radar and tracking",
    "rlvr_grpo": "reinforcement learning and GRPO",
    "robot_learning": "robot learning",
    "fdv_deepdir": "your fdv search engine",
    "archimind": "ArchiMind",
    "oss_foundations": "your open-source work",
    "core_ml": "core ML fundamentals",
    "recruiter_curveballs": "behavioural questions",
}


class TopicResolver:
    """Maps spoken topics ("CUDA kernels", "my radar work", "behavioural") onto the bank."""

    def __init__(self, bank: ResumeBank) -> None:
        self.bank = bank
        self._domain_text = {
            d.id: (d.id.replace("_", " ") + " " + d.title).lower() for d in bank.domains.values()
        }

    @staticmethod
    def _tokens(text: str) -> set[str]:
        out = set()
        for t in re.findall(r"[a-z0-9+#.]+", text.lower()):
            if len(t) > 2 or t in {"rl", "c"}:
                out.add(t[:-1] if len(t) > 4 and t.endswith("s") and not t.endswith("ss") else t)
        return out

    def resolve(self, topic: str) -> TopicFocus | None:
        norm = f" {topic.lower()} "
        best_domain, best_hits = None, 0
        for domain_id, aliases in _TOPIC_ALIASES.items():
            if domain_id not in self.bank.domains:
                continue
            hits = sum(
                1 for alias in aliases if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", norm)
            )
            if hits > best_hits:
                best_domain, best_hits = domain_id, hits
        if best_domain is None:
            tokens = self._tokens(topic)
            for domain_id, text in self._domain_text.items():
                hits = len(tokens & self._tokens(text))
                if hits > best_hits:
                    best_domain, best_hits = domain_id, hits
        # Narrow further when the topic names something specific ("warp divergence").
        tokens = self._tokens(topic) - {"questions", "question", "about", "some", "the", "and"}
        scored: list[tuple[int, str]] = []
        if tokens:
            for q in self.bank.questions:
                hay = self._tokens(q.question + " " + q.what_they_really_test)
                overlap = len(tokens & hay)
                if overlap:
                    scored.append((overlap, q.id))
        scored.sort(reverse=True)
        top = scored[0][0] if scored else 0
        narrow = tuple(qid for score, qid in scored if score == top and score >= 2)[:12]
        if best_domain is not None:
            title = SPOKEN_DOMAIN.get(best_domain, self.bank.domains[best_domain].title)
            narrow_in_domain = tuple(q for q in narrow if self.bank.by_id[q].domain == best_domain)
            return TopicFocus(
                label=title if not narrow_in_domain else topic,
                domain=best_domain,
                question_ids=narrow_in_domain,
            )
        if narrow:
            return TopicFocus(label=topic, domain=None, question_ids=narrow)
        return None


# ----------------------------------------------------------------------------- replies


@dataclass
class Reply:
    text: str
    question: BankQuestion | None = None  # set when a *new* question is being asked
    result: SteeringResult | None = None  # set when an answer was just graded
    followup_score: int | None = None
    ended: bool = False
    asked_followup: bool = False
    question_text: str | None = None  # actual (rephrased/work-sample) question shown to UI
    probe_text: str | None = None  # candidate-answer-dependent follow-up probe


class Reactor(Protocol):
    """Optional LLM that rewrites the templated reaction into something more natural."""

    def react(
        self,
        question: BankQuestion,
        answer: str,
        result: SteeringResult,
        persona_framing: str,
        followup: str | None,
    ) -> str | None: ...


_OPENERS = (
    "Hi, thanks for joining. I'm going to ask you a mix of questions, and you can steer us "
    'anytime - just say something like "ask me about CUDA". Let\'s start.',
    "Hey, good to meet you. We'll keep this conversational - answer like you would in a real "
    "round, and tell me if you want to focus on a particular topic. First question.",
    "Hello! Thanks for making the time. I'll jump around a bit; if you'd rather go deep on "
    "something, just say so. Okay, here's the first one.",
)
_TRANSITIONS = (
    "Okay, next one.",
    "Alright, let's switch gears.",
    "Moving on.",
    "Good. Next question.",
    "Let's try another one.",
    "Okay, different angle.",
)
_STRONG = (
    "That's a strong answer.",
    "Nice, that's exactly the kind of answer I'm looking for.",
    "Good - clear and to the point.",
    "Solid. I like that you tied it to real numbers.",
)
_GOOD = ("Okay, that's mostly right.", "Reasonable answer.", "Fair enough.", "Okay, I follow.")
_WEAK = (
    "Hmm, I'm not fully convinced.",
    "Okay - I think you're missing a piece there.",
    "That's a bit off, to be honest.",
    "Not quite.",
)
_UNSTEERED = (
    " You answered it, but you didn't connect it to your own work.",
    " Try to land it on something you've actually built next time.",
)
_RAMBLE = " Try to get to the point faster - lead with the answer."


def _pick(rng: random.Random, options: tuple[str, ...]) -> str:
    return rng.choice(options)


# Each scenario preserves the competency tested by the original bank item. The
# original question is safer than an invented scenario when we have not reviewed one.
_SCENARIOS: dict[str, str] = {
    "cuda_gpu-001": (
        "Suppose you're moving a loop from the CPU to a GPU. How does a CUDA kernel turn "
        "that loop into parallel work?"
    ),
    "cuda_gpu-002": (
        "Suppose a GPU launch has thousands of work items and only a few streaming "
        "multiprocessors. How does CUDA organize and schedule that work?"
    ),
    "cuda_gpu-003": (
        "Suppose you're splitting an image ranking pipeline between the CPU and GPU. "
        "How would you decide which code runs on the host and which runs on the device?"
    ),
    "cuda_gpu-004": (
        "Suppose threads in a block repeatedly read the same tile of input. "
        "How would you decide where to store the tile and each thread's temporary values?"
    ),
    "cuda_gpu-005": (
        "Suppose some threads skip a branch while the others load a shared tile. "
        "How would you make sure no thread reads the tile before it's ready?"
    ),
    "cpp_systems-001": (
        "Suppose a C++ function acquires a lock and then throws before it reaches its cleanup "
        "code. How would you make sure the lock is released on every path?"
    ),
    "cpp_systems-002": (
        "Suppose a cache and a worker both use an object, and an observer must not keep it alive. "
        "How would you model ownership in C++?"
    ),
    "cpp_systems-004": (
        "Suppose a C++ vector reallocates, and moving one of its elements might throw. "
        "Why might the vector choose to copy the elements instead?"
    ),
    "llm_serving_hpc-001": (
        "Suppose a teammate needs to run GPU inference on the shared Aptiv cluster. "
        "How would you explain what Slurm does between submission and execution?"
    ),
    "llm_serving_hpc-002": (
        "Suppose an inference job runs in Docker locally but the shared HPC cluster doesn't "
        "permit a Docker daemon. How would you adapt the packaging for deployment?"
    ),
    "llm_serving_hpc-003": (
        "Suppose you need to decide whether a model can serve 32,000 tokens on a single GPU. "
        "How would you estimate the memory required for its KV cache?"
    ),
    "llm_serving_hpc-004": (
        "Suppose you serve a model on one laptop and also as a high-concurrency GPU service. "
        "How would you choose between llama.cpp and vLLM?"
    ),
    "llm_serving_hpc-005": (
        "Suppose long prompts slow time to first token, but token streaming has a different "
        "performance profile. What accounts for that difference?"
    ),
    "backend_rag-001": (
        "Imagine I'm on call and a job submitted through the Aptiv dashboard never finishes. "
        "Can you trace the job through the platform from submission to result?"
    ),
    "radar_tracking-001": (
        "Suppose two cars return echoes at the same range but have different radial speeds. "
        "How would an FMCW radar separate them?"
    ),
    "rlvr_grpo-001": (
        "Suppose you're training a model on math problems with automatically checkable answers. "
        "How would a verifier change the training setup compared with human preference feedback?"
    ),
    "robot_learning-001": (
        "Imagine I'm reviewing Project Aegis. Can you walk me through how one task flows from "
        "perceiving the scene to making contact?"
    ),
    "core_ml-001": (
        "Suppose you're implementing training for a small neural network from scratch. "
        "How would you figure out how changing an early weight affects the final loss?"
    ),
    "core_ml-002": (
        "Suppose doubling an input sequence more than doubles the cost of self-attention. "
        "What is the model computing that explains the increase?"
    ),
    "fdv_deepdir-001": (
        "Suppose I have thousands of local photos with unhelpful filenames. "
        "How would fdv help me find a specific image without sending my files to a service?"
    ),
    "archimind-001": (
        "Suppose I'm onboarding to a repository I've never seen. "
        "How would I use ArchiMind to understand its architecture?"
    ),
    "oss_foundations-001": (
        "Walk me through what a scikit-learn user would have experienced before your fix. "
        "What changed because of your contribution?"
    ),
}
_SCENARIO_IDS = frozenset(_SCENARIOS)


def scenario_opening(question: BankQuestion) -> str:
    """Use a reviewed scenario when it preserves the bank's assessment target."""
    return _SCENARIOS.get(question.id, question.question)


_PROBE_PATTERNS = tuple(
    (re.compile(pattern), probe)
    for pattern, probe in (
        (r"\b(memory bandwidth|memory bound|coalesc\w+)\b",
         "What measurement would tell you whether memory traffic is limiting performance?"),
        (r"\b(occupancy|warp divergence|divergent branches)\b",
         "What experiment would show whether changing the launch configuration actually helps?"),
        (r"\b(unique_ptr|shared_ptr|weak_ptr|ownership|raii)\b",
         "What has to be true about the object's lifetime for that approach to be safe?"),
        (r"\b(mutex|lock-free|locking|race condition)\b",
         "How would you test that it still works when two callers arrive at the same time?"),
        (r"\b(quantiz\w+|precision|fp16|int8)\b",
         "What result would make you reject that precision tradeoff?"),
        (r"\b(batch\w+|throughput|p99|tail latency)\b",
         "How would you tell whether that approach still works under peak load?"),
        (r"\b(cache|caching|cached)\b",
         "What happens when the data you're caching changes?"),
        (r"\b(simulation|sim-to-real|pybullet)\b",
         "What check would tell you whether the simulation result transfers to hardware?"),
        (r"\b(metric|metrics|benchmark\w+|profil\w+|tests?|testing)\b",
         "What result from that check would make you change your mind?"),
        (r"\b(because|assum\w+|tradeoff|trade-off)\b",
         "Under what conditions would you make a different choice?"),
    )
)


# ----------------------------------------------------------------------------- brain


@dataclass
class InterviewBrain:
    session: SteeringSession
    persona_key: str = "swe"
    domain: str | None = None
    curveball: bool = False
    reactor: Reactor | None = None
    ask_followups: bool = True
    seed: int | None = None

    current: BankQuestion | None = field(default=None, init=False)
    phase: str = field(default="idle", init=False)  # idle|answer|followup|ended
    focus: TopicFocus | None = field(default=None, init=False)
    results: list[dict[str, object]] = field(default_factory=list, init=False)
    _buffer: list[str] = field(default_factory=list, init=False)
    _followup_buffer: list[str] = field(default_factory=list, init=False)
    _nudged: bool = field(default=False, init=False)
    _last_question_text: str | None = field(default=None, init=False)
    _last_probe_text: str | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self._rng = random.Random(self.seed)
        self.topics = TopicResolver(self.session.bank)
        if self.persona_key not in PERSONAS:
            raise ValueError(f"unknown persona {self.persona_key!r}")

    # ---------------------------------------------------------------- question picking

    @property
    def persona(self):
        return PERSONAS[self.persona_key]

    def pick_question(self, topic: str | None = None) -> tuple[BankQuestion, str | None]:
        """Next question, optionally for a spoken topic. Returns (question, focus label)."""
        label = None
        if topic:
            focus = self.topics.resolve(topic)
            if focus is not None:
                self.focus = focus
                label = focus.label
        focus = self.focus
        if focus and focus.question_ids:
            pool = [q for q in focus.question_ids if q not in self.session._recent[-8:]]
            if pool:
                question = self.session.bank.by_id[self._rng.choice(pool)]
                self.session._recent.append(question.id)
                return question, label
        domain = focus.domain if focus and focus.domain else self.domain
        persona_key = self.persona_key
        question = self.session.next_question(
            persona_key, domain, curveball=self.curveball, prefer_ids=_SCENARIO_IDS
        )
        return question, label

    def _ask(self, question: BankQuestion, prefix: str) -> Reply:
        self.current = question
        self.phase = "answer"
        self._buffer.clear()
        self._followup_buffer.clear()
        self._nudged = False
        asked = scenario_opening(question)
        self._last_question_text = asked
        self._last_probe_text = None
        text = f"{prefix} {asked}".strip()
        return Reply(text=text, question=question, question_text=asked)

    # ---------------------------------------------------------------- public API

    def opening(self) -> Reply:
        question, _ = self.pick_question()
        return self._ask(question, _pick(self._rng, _OPENERS))

    def handle(self, utterance: str) -> Reply:
        self._snapshot = (
            self.current,
            self.phase,
            list(self._buffer),
            list(self._followup_buffer),
            len(self.results),
            self._nudged,
            self.focus,
            self._last_question_text,
            self._last_probe_text,
        )
        if self.phase == "ended":
            return Reply(
                text="The interview has ended. Start a new one whenever you're ready.", ended=True
            )
        if self.current is None:
            return self.opening()
        intent = parse_intent(utterance)
        self._last_utterance = utterance if intent.kind == "answer" else ""
        handler = getattr(self, f"_on_{intent.kind}")
        return handler(utterance, intent)

    def reopen_last(self) -> bool:
        """Undo the last turn: the candidate was only pausing and kept talking.

        Restores the question and the partial answer so the next utterance is appended and the
        whole answer is graded once. Returns False if there is nothing to undo.
        """
        snap = getattr(self, "_snapshot", None)
        if snap is None or self.phase == "ended":
            return False
        current, phase, buffer, fu_buffer, n_results, nudged, focus, opening, probe = snap
        self.current, self.phase, self.focus, self._nudged = current, phase, focus, nudged
        self._buffer, self._followup_buffer = buffer, fu_buffer
        last_text = getattr(self, "_last_utterance", "")
        if last_text:
            (self._followup_buffer if phase == "followup" else self._buffer).append(last_text)
        del self.results[n_results:]
        # If rolling back from followup, also clear the followup_score from the main result.
        if phase == "followup" and self.results:
            self.results[-1].pop("followup_score", None)
            self.results[-1].pop("followup_answer", None)
        # Restore the exact adapted opening/probe text for repeat/rollback.
        self._last_question_text = opening
        self._last_probe_text = probe
        self._snapshot = None
        return True

    def summary(self) -> dict[str, object]:
        graded = [r for r in self.results if "technical_accuracy" in r]
        n = len(graded)

        def avg(key: str) -> float:
            return round(sum(float(r[key]) for r in graded) / n, 2) if n else 0.0

        weakest = sorted(graded, key=lambda r: (r["technical_accuracy"], r["steering_control"]))[:3]
        return {
            "answered": n,
            "avg_accuracy": avg("technical_accuracy"),
            "avg_steering": avg("steering_control"),
            "weakest": [{"id": r["question_id"], "question": r["question"]} for r in weakest],
            "results": self.results,
        }

    # ---------------------------------------------------------------- intent handlers

    def _on_end(self, _utterance: str, _intent: Intent) -> Reply:
        graded_now = self._grade_pending()
        self.phase = "ended"
        summary = self.summary()
        if summary["answered"]:
            n = summary["answered"]
            text = (
                f"Okay, let's wrap up there. You answered {n} question{'s' if n != 1 else ''} - "
                f"average accuracy {summary['avg_accuracy']} and steering "
                f"{summary['avg_steering']} out of five. Your scorecard is on screen. "
                "Thanks, this was good practice."
            )
        else:
            text = "No problem, let's stop here. Thanks for joining - come back anytime."
        return Reply(text=text, ended=True, result=graded_now)

    def _on_repeat(self, _utterance: str, _intent: Intent) -> Reply:
        assert self.current is not None
        if self.phase == "followup":
            probe = self._last_probe_text or self.current.invited_followup
            return Reply(text=f"Follow-up: {probe}", probe_text=probe)
        opening = self._last_question_text or scenario_opening(self.current)
        return Reply(text=opening, question_text=opening)

    def _on_clarify(self, _utterance: str, _intent: Intent) -> Reply:
        assert self.current is not None
        focus = self.current.what_they_really_test.rstrip(".")
        return Reply(
            text=f"Let me put it differently - what I'm really trying to understand is "
            f"{focus[0].lower() + focus[1:]}. Take it from there."
        )

    def _on_hint(self, _utterance: str, _intent: Intent) -> Reply:
        assert self.current is not None
        return Reply(text=f"Here's a nudge: think about {self.current.target_anchor}.")

    def _on_think(self, _utterance: str, _intent: Intent) -> Reply:
        return Reply(text=_pick(self._rng, ("Sure, take your time.", "No rush.", "Take a moment.")))

    def _on_feedback(self, _utterance: str, _intent: Intent) -> Reply:
        graded = [r for r in self.results if "technical_accuracy" in r]
        if not graded:
            return Reply(text="We haven't scored anything yet - give this one a go first.")
        last = graded[-1]
        tip = (last.get("feedback") or ["Keep it direct and land it on a number."])[0]
        return Reply(
            text=f"On the last one: accuracy {last['technical_accuracy']}, steering "
            f"{last['steering_control']} out of five. {tip} Now, back to the question."
        )

    def _on_skip(self, _utterance: str, _intent: Intent) -> Reply:
        result = self._grade_pending() if self.phase == "followup" else None
        question, _ = self.pick_question()
        reply = self._ask(question, "No problem, let's skip that.")
        reply.result = result
        return reply

    def _on_topic(self, utterance: str, intent: Intent) -> Reply:
        result = self._grade_pending()
        focus = self.topics.resolve(intent.topic)
        if focus is None:
            # Unknown topic - treat the utterance as part of the answer instead of dropping it.
            if self.phase in {"answer", "followup"} and len(utterance.split()) > 6:
                return self._on_answer(utterance, Intent("answer"))
            question, _ = self.pick_question()
            reply = self._ask(
                question,
                f"I don't have questions prepared on {intent.topic}, so let's do something close.",
            )
            reply.result = result
            return reply
        self.focus = focus
        question, _ = self.pick_question()
        reply = self._ask(question, f"Sure, let's focus on {focus.label}.")
        reply.result = result
        return reply

    def _on_answer(self, utterance: str, _intent: Intent) -> Reply:
        assert self.current is not None
        if self.phase == "followup":
            self._followup_buffer.append(utterance)
            text = " ".join(self._followup_buffer)
            if self._needs_more(text):
                return Reply(text=self._nudge())
            return self._finish_followup()
        self._buffer.append(utterance)
        text = " ".join(self._buffer)
        if self._needs_more(text):
            return Reply(text=self._nudge())
        return self._finish_answer()

    # ---------------------------------------------------------------- grading

    def begin_external_question(self, question: BankQuestion) -> None:
        """Gemini Live asks the question itself; just track it."""
        self.current = question
        self.phase = "answer"
        self._buffer.clear()
        self._followup_buffer.clear()

    def grade_external(
        self, answer: str, followup_answer: str = ""
    ) -> tuple[SteeringResult | None, int | None]:
        """Grade a question the Live model asked: main answer + optional follow-up answer."""
        if self.current is None or len(answer.split()) < 4:
            return None, None
        result = self.session.submit(self.current, answer)
        self._record(result, answer)
        followup_score = None
        if len(followup_answer.split()) >= 4:
            followup_score, _ = self.session.evaluator.evaluate_followup(
                self.current, followup_answer
            )
            self.results[-1]["followup_score"] = followup_score
            self.results[-1]["followup_answer"] = followup_answer
        return result, followup_score

    def _needs_more(self, text: str) -> bool:
        """Very short fragments ("so basically...") are a pause, not an answer."""
        words = text.split()
        if self._nudged:
            return False
        trailing = text.rstrip().endswith((",", "and", "so", "because", "but", "..."))
        return len(words) < 7 or (len(words) < 15 and trailing)

    def _nudge(self) -> str:
        self._nudged = True
        return _pick(self._rng, ("Mm-hmm, go on.", "Okay, keep going.", "Go ahead.", "Right..."))

    def _record(self, result: SteeringResult, answer: str) -> None:
        assert self.current is not None
        entry = result.to_dict()
        entry.update(
            {
                "question": self.current.question,
                "domain": self.current.domain,
                "answer": answer,
                "ideal_answer": self.current.direct_answer_30s,
                "steering_pivot": self.current.steering_pivot,
                "target_anchor": self.current.target_anchor,
                "invited_followup": self.current.invited_followup,
                "knockout_answer": self.current.knockout_answer,
                "red_flags": list(self.current.red_flags_to_avoid),
            }
        )
        self.results.append(entry)

    def _grade_pending(self) -> SteeringResult | None:
        """Grade whatever was said for the current question before leaving it."""
        if self.current is None:
            return None
        if self.phase == "answer" and self._buffer:
            answer = " ".join(self._buffer)
            result = self.session.submit(self.current, answer)
            self._record(result, answer)
            self._buffer.clear()
            return result
        if self.phase == "followup":
            self._save_probe_answer()
        return None

    def _reaction(self, result: SteeringResult) -> str:
        acc, steer = result.technical_accuracy, result.steering_control
        if result.traps_triggered:
            return "Hmm - careful there. " + result.traps_triggered[0]
        if acc >= 4:
            base = _pick(self._rng, _STRONG)
        elif acc >= 2:
            base = _pick(self._rng, _GOOD)
        else:
            base = _pick(self._rng, _WEAK)
        if acc < 4 and result.missed_terms:
            base += f" I was hoping you'd mention {result.missed_terms[0]}."
        if acc >= 3 and steer <= 2:
            base += _pick(self._rng, _UNSTEERED)
        if result.word_count > 170:
            base += _RAMBLE
        return base

    def _candidate_probe(self, answer: str) -> str:
        """Ask about an observed choice without inferring what the candidate meant."""
        normalized = answer.casefold()
        for pattern, probe in _PROBE_PATTERNS:
            if pattern.search(normalized):
                return probe
        return "What would be your first concrete step?"

    def _finish_answer(self) -> Reply:
        assert self.current is not None
        answer = " ".join(self._buffer)
        result = self.session.submit(self.current, answer)
        self._record(result, answer)
        self._buffer.clear()
        if self.ask_followups:
            probe = self._candidate_probe(answer)
            self._last_probe_text = probe
            self.results[-1]["adaptive_probe"] = probe
            self.phase = "followup"
            self._nudged = False
            return Reply(text=probe, result=result, asked_followup=True, probe_text=probe)
        question, _ = self.pick_question()
        reaction = self._reaction(result)
        if self.reactor is not None:
            try:
                rewritten = self.reactor.react(self.current, answer, result, self.persona.framing, None)
            except Exception:  # Optional enhancement must not break the local call.
                rewritten = None
            if rewritten and "?" not in rewritten:
                reaction = rewritten
        reply = self._ask(question, f"{reaction} {_pick(self._rng, _TRANSITIONS)}")
        reply.result = result
        return reply

    def _finish_followup(self) -> Reply:
        self._save_probe_answer()
        question, _ = self.pick_question()
        return self._ask(question, f"Thanks. {_pick(self._rng, _TRANSITIONS)}")

    def _save_probe_answer(self) -> None:
        if self.results and self._followup_buffer:
            self.results[-1]["followup_answer"] = " ".join(self._followup_buffer)
        self._followup_buffer.clear()

    @property
    def current_question_text(self) -> str | None:
        """The exact adapted opening text for the current question."""
        return self._last_question_text or (scenario_opening(self.current) if self.current else None)

    @property
    def current_probe_text(self) -> str | None:
        """The exact probe text for the current follow-up."""
        return self._last_probe_text


def split_sentences(text: str) -> list[str]:
    """Split for low-latency TTS: speak the first sentence while the rest synthesizes."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", text.strip())
    out: list[str] = []
    for part in parts:
        if out and len(out[-1]) < 25:
            out[-1] = f"{out[-1]} {part}"
        else:
            out.append(part)
    return [p for p in out if p]
