from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

import streamlit as st

from interview_coach.flow_12_resume_bank import BankQuestion, ResumeBank, load_bank
from interview_coach.flow_13_steering import (
    PERSONAS,
    LLMSteeringGrader,
    ProgressStore,
    SteeringResult,
    SteeringSession,
)

if TYPE_CHECKING:  # heavy imports (chromadb, pypdf, genai) only load in Classic mode
    from interview_coach.flow_01_models import InterviewSection, ResumeProfile
    from interview_coach.flow_10_service import InterviewService

STEERING_MODE = "Steering Mode (instant, offline)"
CLASSIC_MODE = "Classic Coach (resume + Gemini)"


# ============================================================================ Steering Mode


@st.cache_resource
def get_bank() -> ResumeBank:
    return load_bank()


@st.cache_resource
def get_steering_session() -> SteeringSession:
    return SteeringSession(get_bank(), ProgressStore())


def _score_badge(label: str, score: int) -> None:
    st.metric(label, f"{score}/5", delta=None)
    st.progress(score / 5)


def render_steering_result(question: BankQuestion, result: SteeringResult) -> None:
    left, right = st.columns(2)
    with left:
        _score_badge("Technical Accuracy", result.technical_accuracy)
    with right:
        _score_badge("Steering Control", result.steering_control)
    st.caption(
        f"{result.word_count} words · grader: {result.grader} · "
        f"anchor terms landed: {', '.join(result.anchor_hits) or 'none'}"
    )
    for line in result.feedback:
        (st.error if line.startswith("RED FLAG") else st.warning)(line)

    st.markdown("**What they really test** - " + question.what_they_really_test)
    st.markdown("**Ideal 30-second answer**")
    st.info(question.direct_answer_30s)
    st.markdown(f"**Steering pivot** → _{question.target_anchor}_")
    st.success(question.steering_pivot)
    st.markdown("**Interviewer follow-up (your pivot invites this)**")
    st.write(question.invited_followup)
    with st.expander("Knockout answer"):
        st.write(question.knockout_answer)
    with st.expander("Red flags to avoid"):
        for flag in question.red_flags_to_avoid:
            st.write("- " + flag)


def render_weak_spots(session: SteeringSession) -> None:
    report = session.progress.weak_spots(session.bank)
    rows = [
        {
            "Domain": row["title"],
            "Seen": f"{row['attempted']}/{row['total']}",
            "Avg accuracy": row["avg_accuracy"],
            "Avg steering": row["avg_steering"],
            "Due": row["due"],
        }
        for row in report["domains"]
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    if report["weakest_questions"]:
        st.caption(
            "Weakest questions (spaced repetition brings these back first; missed "
            "C++20/CUDA fundamentals return the next day):"
        )
        st.dataframe(report["weakest_questions"], use_container_width=True, hide_index=True)


def render_steering_mode() -> None:
    session = get_steering_session()
    bank = session.bank
    st.title("Steering Mode")
    st.caption(
        f"{len(bank.by_id)} resume-grounded questions across {len(bank.domains)} domains. "
        "Answer directly in 20-30 s, then pivot onto your strongest proven anchor."
    )

    with st.sidebar:
        st.header("Interviewer")
        persona_key = st.selectbox(
            "Persona",
            list(PERSONAS),
            index=list(PERSONAS).index("principal"),
            format_func=lambda key: PERSONAS[key].label,
        )
        st.caption(PERSONAS[persona_key].framing)
        domain_options = ["(persona default)", *bank.domains]
        domain_choice = st.selectbox(
            "Domain",
            domain_options,
            format_func=lambda d: d if d.startswith("(") else bank.domains[d].title,
        )
        curveball = st.toggle("Curveballs (off-angle prompts)", value=False)
        llm = LLMSteeringGrader(session.evaluator)
        deep_grade = st.toggle(
            "Deep-grade with Gemini",
            value=False,
            disabled=not llm.available,
            help="Needs GEMINI_API_KEY. Local grading is instant.",
        )

    domain = None if domain_choice.startswith("(") else domain_choice
    if st.button("Ask next question", type="primary", use_container_width=True):
        st.session_state["steer_q"] = session.next_question(
            persona_key, domain, curveball=curveball
        )
        st.session_state["steer_result"] = None
        st.session_state["steer_answer"] = ""

    question: BankQuestion | None = st.session_state.get("steer_q")
    if question:
        st.subheader(f"{PERSONAS[persona_key].label} asks:")
        st.markdown(f"### {question.question}")
        st.caption(
            f"{bank.domains[question.domain].title} · {question.difficulty} · "
            f"{question.interviewer_background} · {question.id}"
        )
        with st.expander("Hint"):
            st.write("They're really testing: " + question.what_they_really_test)
            st.write("Land on: " + question.target_anchor)
        st.text_area("Your answer (aim for ~60-90 words)", key="steer_answer", height=180)
        if st.button("Submit answer", use_container_width=True):
            answer = st.session_state.get("steer_answer", "").strip()
            if not answer:
                st.warning("Write an answer first.")
            else:
                grader = llm if (deep_grade and llm.available) else session.evaluator
                st.session_state["steer_result"] = session.submit(question, answer, grader=grader)

        result: SteeringResult | None = st.session_state.get("steer_result")
        if result and result.question_id == question.id:
            render_steering_result(question, result)

    with st.expander("Weak spots & progress", expanded=not question):
        render_weak_spots(session)
        st.caption(f"Progress file: {session.progress.path}")


# ============================================================================ Classic Coach


@st.cache_resource(show_spinner="Starting coach (SQLite + ChromaDB)...")
def get_service() -> InterviewService:
    from interview_coach.flow_10_service import InterviewService

    return InterviewService()


@st.cache_data(show_spinner=False)
def _cached_profile_dump(manual_text: str, pdf_path: str, mtime: float) -> dict:
    # PDF parsing used to run on *every* rerun; cache it keyed by file mtime + notes.
    from interview_coach.flow_02_resume import ResumeParser

    path = Path(pdf_path) if pdf_path else None
    return ResumeParser().extract_profile(pdf_path=path, manual_text=manual_text).model_dump()


def ensure_resume_profile(service: InterviewService) -> ResumeProfile:
    from interview_coach.flow_01_models import ResumeProfile

    manual_text = st.session_state.get("manual_resume_notes", "")
    default_path = service.settings.default_resume_path
    exists = default_path.exists()
    mtime = default_path.stat().st_mtime if exists else 0.0
    data = _cached_profile_dump(manual_text, str(default_path) if exists else "", mtime)
    profile = ResumeProfile.model_validate(data)
    st.session_state["resume_profile"] = profile
    return profile


def current_jd_text(service: InterviewService) -> str | None:
    enabled = st.session_state.get("enable_jd", False)
    upload = st.session_state.get("jd_upload")
    if not enabled:
        st.session_state.pop("jd_text", None)
        return None
    if upload is not None:
        st.session_state["jd_text"] = service.extract_temporary_text(upload.name, upload.getvalue())
    return st.session_state.get("jd_text")


def key_for(prefix: str, section: InterviewSection) -> str:
    return f"{prefix}_{section.value}"


def render_section(
    service: InterviewService,
    section: InterviewSection,
    resume_profile: ResumeProfile,
    jd_text: str | None,
) -> None:
    current_question_key = key_for("current_question", section)
    answer_key = key_for("answer", section)
    last_record_key = key_for("last_record", section)
    due_reviews = service.due_count(section)

    top_left, top_right = st.columns([0.35, 0.65])
    with top_left:
        st.metric("Due Reviews", due_reviews)
    with top_right:
        st.caption(
            "Questions are generated from your resume, the source-topic catalog, "
            "past answers, and spaced-repetition history."
        )

    ask_key = key_for("ask_next", section)
    if st.button(f"Ask Next {section.label} Question", key=ask_key, use_container_width=True):
        with st.spinner("Generating question..."):
            st.session_state[current_question_key] = service.generate_question(
                section=section,
                resume_profile=resume_profile,
                jd_text=jd_text,
            )
        st.session_state[answer_key] = ""

    question = st.session_state.get(current_question_key)
    if question:
        st.subheader("Current Question")
        if question.active_recall_note:
            st.info(question.active_recall_note)
        st.write(question.question)
        with st.expander("Question Context"):
            st.write(question.rationale)
            if question.topics:
                st.write("Topics: " + ", ".join(question.topics))
            if question.source_inspiration:
                st.write("Source inspiration: " + " | ".join(question.source_inspiration))

        st.text_area(
            "Write your answer",
            key=answer_key,
            height=220,
            placeholder="Write the answer as if you are in a written interview round.",
        )
        submit_key = key_for("submit_answer", section)
        if st.button("Submit Answer", key=submit_key, type="primary", use_container_width=True):
            answer_text = st.session_state.get(answer_key, "").strip()
            if not answer_text:
                st.warning("Write an answer before submitting.")
            else:
                with st.spinner("Evaluating..."):
                    record = service.evaluate_answer(
                        candidate=question,
                        answer_text=answer_text,
                        resume_profile=resume_profile,
                        jd_text=jd_text,
                    )
                st.session_state[last_record_key] = record
                st.session_state[current_question_key] = None
                st.session_state[answer_key] = ""
                st.rerun()

    last_record = st.session_state.get(last_record_key)
    if last_record:
        st.subheader("Latest Feedback")
        metric_left, metric_right = st.columns(2)
        with metric_left:
            st.metric("Score", f"{last_record.score}/5")
        with metric_right:
            st.metric("Next Review", last_record.due_at.strftime("%Y-%m-%d"))
        if last_record.strengths:
            st.write("Strengths")
            for strength in last_record.strengths:
                st.write(f"- {strength}")
        if last_record.gaps:
            st.write("Gaps")
            for gap in last_record.gaps:
                st.write(f"- {gap}")
        st.write("Coaching")
        st.write(last_record.coaching_note)
        if last_record.follow_up:
            st.write("Follow-up")
            st.write(last_record.follow_up)

    history = service.recent_history(section=section)
    if history:
        st.subheader("Recent History")
        rows = [
            {
                "Question": entry.question,
                "Score": entry.score,
                "Due": entry.due_at.strftime("%Y-%m-%d"),
                "Topics": ", ".join(entry.topics),
            }
            for entry in history
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)


def render_classic_mode() -> None:
    from interview_coach.flow_01_models import InterviewSection

    sections = [
        InterviewSection.RESUME,
        InterviewSection.GITHUB,
        InterviewSection.DEEP_DIVE,
        InterviewSection.CODING,
        InterviewSection.HR,
    ]
    service = get_service()

    st.title("Interview Memory Coach")
    st.caption(
        "Local-first interview preparation with SQLite + ChromaDB memory, "
        "spaced repetition, and optional Gemini generation."
    )

    with st.sidebar:
        st.header("Context")
        default_resume = service.settings.default_resume_path
        if Path(default_resume).exists():
            st.success(f"Default resume detected: {default_resume.name}")
        else:
            st.warning("No default resume PDF found. Use the manual notes field below.")

        st.text_area(
            "Manual resume notes override",
            key="manual_resume_notes",
            height=180,
            placeholder="Optional: add extra resume notes or corrections here.",
        )
        if st.button("Reload Resume Context", use_container_width=True):
            _cached_profile_dump.clear()

        st.divider()
        st.toggle("Enable temporary JD targeting", key="enable_jd")
        st.file_uploader(
            "Upload JD (.txt, .md, .pdf)",
            type=["txt", "md", "pdf"],
            key="jd_upload",
            help=(
                "Stored only in session memory unless you explicitly enable external "
                "sync via env config."
            ),
        )

    resume_profile = ensure_resume_profile(service)
    jd_text = current_jd_text(service)

    summary_left, summary_right = st.columns(2)
    with summary_left:
        st.subheader("Resume Summary")
        st.write(
            resume_profile.compact_summary() or "Resume context will appear here after loading."
        )
    with summary_right:
        st.subheader("Focus Areas")
        if resume_profile.focus_areas:
            st.write(", ".join(resume_profile.focus_areas))
        else:
            st.write("No resume focus areas extracted yet.")

    # Render only the selected section (st.tabs ran all five + their DB queries every rerun).
    section = st.radio(
        "Section",
        sections,
        format_func=lambda s: s.label,
        horizontal=True,
        label_visibility="collapsed",
    )
    render_section(service, section, resume_profile, jd_text)


# ============================================================================ entry


def main() -> None:
    st.set_page_config(page_title="Interview Coach", layout="wide")
    st.link_button(
        "Open voice interview ↗",
        f"http://127.0.0.1:{os.getenv('INTERVIEW_PORT', '8790')}/",
        help="Meet your AI interviewer in a separate call. Answer out loud; no typing required.",
    )
    with st.sidebar:
        mode = st.radio("Mode", [STEERING_MODE, CLASSIC_MODE], index=0)
        st.divider()
    if mode == STEERING_MODE:
        render_steering_mode()
    else:
        render_classic_mode()


if __name__ == "__main__":
    main()
