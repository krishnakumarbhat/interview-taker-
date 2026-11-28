"""Terminal Steering Mode - instant, offline drill loop.

interview-steer                              # interactive, persona picker
interview-steer -p principal -d cuda_gpu     # strict C++/CUDA principal, CUDA domain
interview-steer -p recruiter --curveball     # off-angle prompts
interview-steer --stats                      # weak-spot report
interview-steer --list                       # domains + counts
interview-steer --question-id cuda_gpu-001 --answer "A CUDA kernel is ..."   # one-shot grade
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path

from interview_coach.flow_12_resume_bank import BankQuestion, load_bank, validate_bank_dir
from interview_coach.flow_13_steering import (
    PERSONAS,
    LLMSteeringGrader,
    ProgressStore,
    SteeringResult,
    SteeringSession,
)

WIDTH = 96
BOLD, DIM, GREEN, YELLOW, RED, CYAN, RESET = (
    "\033[1m",
    "\033[2m",
    "\033[32m",
    "\033[33m",
    "\033[31m",
    "\033[36m",
    "\033[0m",
)


def _c(code: str, text: str) -> str:
    return f"{code}{text}{RESET}" if sys.stdout.isatty() else text


def _wrap(text: str, indent: str = "  ") -> str:
    return textwrap.fill(text, width=WIDTH, initial_indent=indent, subsequent_indent=indent)


def _bar(score: int) -> str:
    color = GREEN if score >= 4 else YELLOW if score >= 3 else RED
    return _c(color, "#" * score + "." * (5 - score)) + f" {score}/5"


def read_answer(prompt: str) -> str:
    print(_c(DIM, f"{prompt} (finish with an empty line; /skip, /hint, /quit)"))
    lines: list[str] = []
    while True:
        try:
            line = input("> " if not lines else "  ")
        except EOFError:
            break
        if not line.strip():
            if lines:
                break
            continue
        if line.strip() in {"/skip", "/hint", "/quit"} and not lines:
            return line.strip()
        lines.append(line)
    return "\n".join(lines).strip()


def print_question(q: BankQuestion, persona_key: str, number: int) -> None:
    persona = PERSONAS[persona_key]
    print()
    print(
        _c(BOLD, f"[{number}] {persona.label}")
        + _c(DIM, f"  ·  {q.domain} · {q.difficulty} · {q.id}")
    )
    print(_c(CYAN, _wrap(q.question, "  Q: ")))


def print_result(q: BankQuestion, r: SteeringResult) -> None:
    print()
    print(f"  Technical Accuracy  {_bar(r.technical_accuracy)}")
    print(
        f"  Steering Control    {_bar(r.steering_control)}   ({r.word_count} words, grader={r.grader})"  # noqa: E501
    )
    for line in r.feedback:
        color = RED if line.startswith("RED FLAG") else YELLOW
        print(_c(color, _wrap("- " + line)))
    print(_c(BOLD, "\n  What they really test:"))
    print(_wrap(q.what_they_really_test, "    "))
    print(_c(BOLD, "  Ideal 30-second answer:"))
    print(_wrap(q.direct_answer_30s, "    "))
    print(_c(BOLD, "  Steering pivot") + _c(DIM, f"  -> {q.target_anchor}"))
    print(_c(GREEN, _wrap(q.steering_pivot, "    ")))
    print(_c(BOLD, "  Red flags to avoid:"))
    for flag in q.red_flags_to_avoid[:4]:
        print(_wrap("x " + flag, "    "))


def run_followup(session: SteeringSession, q: BankQuestion) -> None:
    print(_c(BOLD, "\n  Interviewer follow-up: ") + _c(CYAN, q.invited_followup))
    answer = read_answer("  Your follow-up answer")
    if answer and not answer.startswith("/"):
        score, missed = session.evaluator.evaluate_followup(q, answer)
        print(f"  Follow-up accuracy  {_bar(score)}")
        if missed and score < 4:
            print(_c(YELLOW, _wrap("- Missing: " + ", ".join(missed[:6]))))
    print(_c(BOLD, "  Knockout answer:"))
    print(_c(GREEN, _wrap(q.knockout_answer, "    ")))


def pick_persona_interactive() -> str:
    keys = list(PERSONAS)
    print(_c(BOLD, "Pick an interviewer persona:"))
    for i, key in enumerate(keys, 1):
        print(f"  {i}. {PERSONAS[key].label:<28} {_c(DIM, PERSONAS[key].framing)}")
    try:
        choice = input("persona [1-5, default 5]: ").strip()
    except EOFError:
        choice = ""
    return (
        keys[int(choice) - 1] if choice.isdigit() and 1 <= int(choice) <= len(keys) else "principal"
    )


def print_stats(session: SteeringSession) -> None:
    report = session.progress.weak_spots(session.bank)
    print(_c(BOLD, f"{'domain':<22}{'seen':>9}{'acc':>7}{'steer':>7}{'due':>6}"))
    for row in report["domains"]:
        acc = "-" if row["avg_accuracy"] is None else f"{row['avg_accuracy']:.1f}"
        steer = "-" if row["avg_steering"] is None else f"{row['avg_steering']:.1f}"
        print(
            f"{row['domain']:<22}{row['attempted']:>4}/{row['total']:<4}{acc:>7}{steer:>7}{row['due']:>6}"
        )
    if report["weakest_questions"]:
        print(_c(BOLD, "\nWeakest (drilled first):"))
        for item in report["weakest_questions"]:
            print(
                f"  {item['id']:<26} acc {item['accuracy']} / steer {item['steering']}  {item['question'][:52]}"  # noqa: E501
            )
    print(_c(DIM, f"\nprogress file: {session.progress.path}"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="interview-steer", description="Resume-grounded Steering Mode drill."
    )
    parser.add_argument("-p", "--persona", choices=sorted(PERSONAS), help="interviewer persona")
    parser.add_argument(
        "-d", "--domain", help="domain id (see --list); default: persona default / all"
    )
    parser.add_argument(
        "-n", "--count", type=int, default=0, help="stop after N questions (0 = until /quit)"
    )
    parser.add_argument(
        "--curveball", action="store_true", help="mix in off-angle / adversarial prompts"
    )
    parser.add_argument("--no-followup", action="store_true", help="skip the follow-up round")
    parser.add_argument(
        "--llm", action="store_true", help="deep-grade with Gemini if GEMINI_API_KEY is set"
    )
    parser.add_argument("--list", action="store_true", help="list domains and question counts")
    parser.add_argument("--stats", action="store_true", help="show weak-spot report")
    parser.add_argument("--validate", action="store_true", help="validate bank schema and exit")
    parser.add_argument("--question-id", help="grade one specific question (with --answer)")
    parser.add_argument("--answer", help="answer text for one-shot grading (prints JSON)")
    parser.add_argument("--bank", type=Path, help="bank dir (default: data/resume_bank)")
    parser.add_argument("--progress", type=Path, help="progress JSON path")
    parser.add_argument("--seed", type=int, help="RNG seed (reproducible question order)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.validate:
        problems = validate_bank_dir(args.bank)
        print("OK: bank schema valid" if not problems else "\n".join(problems))
        return 0 if not problems else 1

    bank = load_bank(args.bank)
    if args.domain and args.domain not in bank.domains:
        print(
            f"unknown domain {args.domain!r}; choose from: {', '.join(bank.domains)}",
            file=sys.stderr,
        )
        return 2
    session = SteeringSession(bank, ProgressStore(args.progress), seed=args.seed)

    if args.list:
        for domain_id, domain in bank.domains.items():
            print(f"{len(domain.questions):>4}  {domain_id:<22} {domain.title}")
        print(f"{len(bank.by_id):>4}  TOTAL")
        return 0
    if args.stats:
        print_stats(session)
        return 0

    grader = LLMSteeringGrader(session.evaluator) if args.llm else session.evaluator
    if args.llm and not grader.available:  # type: ignore[union-attr]
        print(_c(YELLOW, "GEMINI_API_KEY not set - using the instant local grader."))

    if args.question_id or args.answer is not None:
        if not (args.question_id and args.answer is not None):
            print("--question-id and --answer must be used together", file=sys.stderr)
            return 2
        question = bank.by_id.get(args.question_id)
        if question is None:
            print(f"unknown question id {args.question_id!r}", file=sys.stderr)
            return 2
        result = session.submit(question, args.answer, grader=grader)
        print(
            json.dumps(
                {
                    **result.to_dict(),
                    "steering_pivot": question.steering_pivot,
                    "knockout_answer": question.knockout_answer,
                },
                indent=2,
            )
        )
        return 0

    persona_key = args.persona or pick_persona_interactive()
    print(_c(DIM, f"{PERSONAS[persona_key].label}: {PERSONAS[persona_key].framing}"))
    asked = 0
    while not args.count or asked < args.count:
        question = session.next_question(persona_key, args.domain, curveball=args.curveball)
        asked += 1
        print_question(question, persona_key, asked)
        answer = read_answer("Your answer")
        if answer == "/quit":
            break
        if answer == "/skip":
            continue
        if answer == "/hint":
            print(_c(DIM, _wrap("Hint - they're testing: " + question.what_they_really_test)))
            print(_c(DIM, _wrap("Land on: " + question.target_anchor)))
            answer = read_answer("Your answer")
            if answer in {"/quit", "/skip", ""}:
                if answer == "/quit":
                    break
                continue
        result = session.submit(question, answer, grader=grader)
        print_result(question, result)
        if not args.no_followup:
            run_followup(session, question)
    print()
    print_stats(session)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
