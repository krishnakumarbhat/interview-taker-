import pytest

from interview_coach.flow_12_resume_bank import load_bank
from interview_coach.flow_13_steering import ProgressStore, SteeringSession
from interview_coach.flow_15_voice_brain import (
    InterviewBrain,
    TopicResolver,
    parse_intent,
    scenario_opening,
    split_sentences,
)
from interview_coach.flow_16_speech import normalize_for_speech


@pytest.fixture(scope="module")
def bank():
    return load_bank()


@pytest.fixture
def brain(bank, tmp_path):
    session = SteeringSession(bank, ProgressStore(tmp_path / "p.json"), seed=5)
    return InterviewBrain(session, "swe", seed=5)


def ideal(q) -> str:
    return q.direct_answer_30s + " " + q.steering_pivot


# ----------------------------------------------------------------- intents / topics


@pytest.mark.parametrize(
    ("text", "kind", "topic"),
    [
        ("ok ask me questions based on CUDA", "topic", "CUDA"),
        ("ask me about warp divergence", "topic", "warp divergence"),
        ("Ask me a few questions on Kalman filters", "topic", "Kalman filters"),
        ("okay so, let's switch to C++", "topic", "C++"),
        ("can we cover HR stuff", "topic", "HR"),
        ("next question", "skip", ""),
        ("can you repeat that", "repeat", ""),
        ("how did I do", "feedback", ""),
        ("give me a second", "think", ""),
        ("let's end the interview", "end", ""),
        ("what do you mean", "clarify", ""),
    ],
)
def test_parse_intent(text: str, kind: str, topic: str) -> None:
    intent = parse_intent(text)
    assert intent.kind == kind
    assert intent.topic == topic


def test_long_answer_mentioning_a_command_is_still_an_answer() -> None:
    text = (
        "Basically the warp executes both paths, so let's talk about divergence costs in "
        "kernels where branches split threads unevenly"
    )
    assert parse_intent(text).kind == "answer"


@pytest.mark.parametrize(
    ("topic", "domain"),
    [
        ("CUDA", "cuda_gpu"),
        ("C++", "cpp_systems"),
        ("my radar work", "radar_tracking"),
        ("reinforcement learning", "rlvr_grpo"),
        ("behavioural", "recruiter_curveballs"),
        ("the hackathon project", "archimind"),
    ],
)
def test_topic_resolver_maps_spoken_topics(bank, topic: str, domain: str) -> None:
    focus = TopicResolver(bank).resolve(topic)
    assert focus is not None and focus.domain == domain


def test_specific_topic_narrows_to_matching_questions(bank) -> None:
    focus = TopicResolver(bank).resolve("Kalman filters")
    assert focus.question_ids and all(
        "kalman" in bank.by_id[q].question.lower() for q in focus.question_ids
    )


# ----------------------------------------------------------------- conversation


def test_opening_greets_and_asks_a_bank_question(brain) -> None:
    reply = brain.opening()
    assert reply.question is not None
    assert reply.question_text is not None
    assert reply.text.endswith(reply.question_text)
    assert brain.phase == "answer"


def test_good_answer_is_graded_then_followup_then_next_question(brain) -> None:
    brain.opening()
    q = brain.current
    reply = brain.handle(ideal(q))
    assert reply.result is not None and reply.result.technical_accuracy >= 4
    assert reply.asked_followup and "?" in reply.text
    assert brain.phase == "followup"
    reply = brain.handle(q.knockout_answer)
    assert reply.followup_score is None
    assert reply.question is not None and reply.question.id != q.id
    assert brain.results[-1]["followup_answer"] == q.knockout_answer
    assert "followup_score" not in brain.results[-1]


def test_short_fragment_gets_a_nudge_not_a_grade(brain) -> None:
    brain.opening()
    reply = brain.handle("so basically")
    assert reply.result is None and brain.results == []
    assert brain.phase == "answer"


def test_trap_answer_is_flagged_without_giving_away_the_answer(brain, bank) -> None:
    brain.opening()
    brain.current = bank.by_id["cuda_gpu-005"]
    reply = brain.handle(
        "Honestly I think a CUDA kernel is basically a convolution filter of "
        "learned weights that slides over the data."
    )
    assert reply.result.traps_triggered
    assert reply.asked_followup
    assert reply.result.traps_triggered[0] not in reply.text


def test_topic_switch_asks_from_that_domain(brain) -> None:
    brain.opening()
    reply = brain.handle("ask me about CUDA")
    assert reply.question.domain == "cuda_gpu"
    assert "CUDA" in reply.text


def test_repeat_returns_exact_adapted_text(brain) -> None:
    brain.opening()
    q = brain.current
    opening_text = brain._last_question_text
    assert opening_text is not None
    # Repeat should return the exact adapted opening text
    repeat_reply = brain.handle("say that again")
    assert opening_text in repeat_reply.text
    assert repeat_reply.question_text == opening_text


def test_repeat_in_followup_returns_exact_probe(brain) -> None:
    brain.opening()
    q = brain.current
    reply = brain.handle(ideal(q))
    assert reply.asked_followup
    probe_text = reply.probe_text
    assert probe_text is not None
    repeat_reply = brain.handle("say that again")
    assert probe_text in repeat_reply.text
    assert repeat_reply.probe_text == probe_text


def test_rollback_restores_state_and_repeats_exact_text(brain) -> None:
    brain.opening()
    q = brain.current
    opening_text = brain._last_question_text
    # Give a partial answer
    first = brain.handle(q.direct_answer_30s)
    assert first.result is not None
    # Rollback
    assert brain.reopen_last() is True
    assert brain.current is q and brain.phase == "answer" and brain.results == []
    # Now repeat should still work with the adapted text
    repeat_reply = brain.handle("say that again")
    assert opening_text in repeat_reply.text


def test_feedback_and_end(brain) -> None:
    brain.opening()
    assert "haven't scored" in brain.handle("how did I do").text
    brain.handle(ideal(brain.current))
    assert "accuracy" in brain.handle("how did I do").text
    end = brain.handle("let's end the interview")
    assert end.ended and brain.phase == "ended"
    assert brain.summary()["answered"] == 1


def test_external_grading_for_live_mode(brain, bank) -> None:
    q = bank.by_id["cpp_systems-001"]
    brain.begin_external_question(q)
    result, fu = brain.grade_external(ideal(q), q.knockout_answer)
    assert result.technical_accuracy >= 4 and fu is not None
    assert brain.results[-1]["question_id"] == q.id
    assert brain.grade_external("um") == (None, None)


# ----------------------------------------------------------------- scenario openings


def test_priority_domains_have_well_authored_scenarios(bank) -> None:
    for qid, anchor in {
        "cuda_gpu-005": "shared tile",
        "cpp_systems-001": "released on every path",
        "llm_serving_hpc-003": "KV cache",
        "core_ml-001": "final loss",
        "radar_tracking-001": "FMCW radar",
        "robot_learning-001": "Project Aegis",
    }.items():
        q = bank.by_id[qid]
        text = scenario_opening(q)
        assert text != q.question
        assert anchor in text and text.count("?") == 1


def test_non_priority_questions_use_contextual_stem(bank) -> None:
    q = bank.by_id["backend_rag-002"]
    assert scenario_opening(q) == q.question


def test_opening_is_grounded_work_sample(brain) -> None:
    reply = brain.opening()
    assert reply.question_text == scenario_opening(reply.question)
    assert reply.question_text in reply.text


def test_candidate_probe_uses_single_clear_question(brain) -> None:
    brain.opening()
    q = brain.current
    answer = q.direct_answer_30s + " " + q.steering_pivot
    reply = brain.handle(answer)
    assert reply.asked_followup
    assert reply.probe_text is not None
    assert "?" in reply.probe_text
    assert len(reply.probe_text) < len(answer)
    # Should be a single question, not a compound "mechanism and falsify"
    assert reply.probe_text.count("?") == 1


def test_low_score_still_gets_probe_but_framed_honestly(brain, bank) -> None:
    brain.opening()
    # Give a deliberately weak but substantial answer (enough words to grade)
    weak_answer = "I think it has something to do with memory but I'm not sure about the details or the exact mechanism."
    reply = brain.handle(weak_answer)
    assert reply.asked_followup
    assert reply.probe_text == "What would be your first concrete step?"


def test_same_question_gets_different_probe_for_different_reasoning(brain, bank) -> None:
    q = bank.by_id["cuda_gpu-004"]
    brain._ask(q, "")
    bandwidth = brain.handle("I'd pay attention to memory bandwidth because we're rereading a large tile.")
    brain._ask(q, "")
    occupancy = brain.handle("I suspect low occupancy because our launch gets very few active warps.")
    assert "memory traffic" in bandwidth.probe_text
    assert "launch configuration" in occupancy.probe_text


def test_probe_deterministic_per_question_answer(brain) -> None:
    """Same answer to same question should yield same probe (seeded RNG)."""
    brain.opening()
    q = brain.current
    answer = q.direct_answer_30s + " " + q.steering_pivot
    reply1 = brain.handle(answer)
    probe1 = reply1.probe_text
    # Rollback and re-answer
    brain.reopen_last()
    reply2 = brain.handle(answer)
    probe2 = reply2.probe_text
    assert probe1 == probe2


def test_repeat_after_rollback_shows_adapted_opening(brain) -> None:
    """Rollback from answer phase restores state and repeat works with adapted text."""
    brain.opening()
    q = brain.current
    opening_text = brain._last_question_text
    assert opening_text is not None
    # Give a partial answer
    brain.handle(q.direct_answer_30s[:20])
    # Rollback
    assert brain.reopen_last() is True
    assert brain.current is q and brain.phase == "answer" and brain.results == []
    # Repeat should work with the exact adapted opening
    repeat_reply = brain.handle("say that again")
    assert opening_text in repeat_reply.text
    assert repeat_reply.question_text == opening_text


def test_rollback_from_followup_restores_state(brain) -> None:
    """Rollback from followup phase restores to followup phase (snapshot behavior)."""
    brain.opening()
    q = brain.current
    probe = brain.handle(q.direct_answer_30s + " " + q.steering_pivot).probe_text
    fu_reply = brain.handle(q.knockout_answer)
    assert fu_reply.followup_score is None
    # Can rollback from followup - restores to followup phase with followup buffer
    assert brain.reopen_last() is True
    assert brain.current is q and brain.phase == "followup"
    # Followup buffer should have the answer minus the last utterance
    assert brain.handle("repeat that").probe_text == probe
    # Results should have the main answer but not the followup score
    assert len(brain.results) == 1
    assert "followup_score" not in brain.results[0] or brain.results[0].get("followup_score") is None


def test_no_callable_str_wrappers(brain) -> None:
    """Ensure current_question_text and current_probe_text are plain strings or None."""
    brain.opening()
    assert isinstance(brain.current_question_text, (str, type(None)))
    assert isinstance(brain.current_probe_text, (str, type(None)))
    # Not callable
    assert not callable(brain.current_question_text)
    assert not callable(brain.current_probe_text)


# ----------------------------------------------------------------- speech text helpers


def test_split_sentences_keeps_short_lead_ins_together() -> None:
    parts = split_sentences("Okay. That's a strong answer. Follow-up: what about warps? And then?")
    assert parts[0] == "Okay. That's a strong answer."
    assert len(parts) == 3


@pytest.mark.parametrize(
    ("raw", "spoken"),
    [
        ("C++20 and unique_ptr", "C plus plus 20 and unique pointer"),
        ("a 1,562x span cut", "a 1,562 times span cut"),
        ("call __syncthreads() first", "call sync threads first"),
        ("fdv uses GRPO - not really", "F D V uses G R P O, not really"),
    ],
)
def test_normalize_for_speech(raw: str, spoken: str) -> None:
    assert normalize_for_speech(raw) == spoken
