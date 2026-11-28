"""Compact authoring helper for resume-bank questions.

Q(difficulty, background, question, tests, answer_30s, pivot, anchor_id,
  invited_followup, knockout, red_flags)

difficulty codes : B basic | I intermediate | S senior | A adversarial
background codes : rec recruiter | swe generalist_swe | mlr ml_researcher
                   | sys systems_principal | hm hiring_manager
red_flags        : "a | b | c"  (pipe-separated) or list
"""

from __future__ import annotations

DIFFICULTY = {"B": "basic", "I": "intermediate", "S": "senior", "A": "adversarial"}
BACKGROUND = {
    "rec": "recruiter",
    "swe": "generalist_swe",
    "mlr": "ml_researcher",
    "sys": "systems_principal",
    "hm": "hiring_manager",
}


def Q(  # noqa: N802 - short authoring constructor
    difficulty: str,
    background: str,
    question: str,
    tests: str,
    answer: str,
    pivot: str,
    anchor: str,
    followup: str,
    knockout: str,
    red_flags: str | list[str],
) -> dict[str, object]:
    flags = red_flags if isinstance(red_flags, list) else [
        part.strip() for part in red_flags.split("|") if part.strip()
    ]
    return {
        "difficulty": DIFFICULTY[difficulty],
        "interviewer_background": BACKGROUND[background],
        "question": question.strip(),
        "what_they_really_test": tests.strip(),
        "direct_answer_30s": answer.strip(),
        "steering_pivot": pivot.strip(),
        "anchor_id": anchor,
        "invited_followup": followup.strip(),
        "knockout_answer": knockout.strip(),
        "red_flags_to_avoid": flags,
    }
