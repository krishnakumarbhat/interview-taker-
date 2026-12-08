# Interview Memory Coach

Local-first interview preparation tool for AI/ML and software engineering interviews.

Core capabilities:

- Default resume-driven interview flow using the local PDF in the workspace.
- Five interview sections: Resume, GitHub, Deep Dive, Coding, and HR.
- Persistent local memory with SQLite for history and ChromaDB for semantic recall.
- Spaced repetition so weak answers come back sooner and strong answers are deferred.
- Optional Gemini-backed question generation and answer evaluation.
- Temporary JD targeting through the UI without persisting the JD by default.

Run locally:

```bash
python3 -m venv .venv
env -u PYTHONPATH .venv/bin/pip install -e .[dev]
./scripts/run_app.sh
```

Environment variables:

- `GEMINI_API_KEY`: enables Gemini question generation and grading.
- `GEMINI_MODEL`: defaults to `gemini-3.1-flash-lite-preview`.
- `ENABLE_SUPABASE_SYNC`: remains `false` by default.

## Steering Mode (resume question bank)

A 312-question bank (26 per domain × 12 domains) grounded in `krishna_resume.pdf/.tex`
lives in `../data/resume_bank/` (one JSON per domain + `index.json`). Every question carries
`direct_answer_30s`, `steering_pivot` → `target_anchor`, `invited_followup`,
`knockout_answer` and `red_flags_to_avoid`.

```bash
./scripts/run_steering.sh -p principal                 # C++20/CUDA principal engineer
./scripts/run_steering.sh -p recruiter --curveball     # recruiter with off-angle prompts
./scripts/run_steering.sh -d rlvr_grpo -n 5            # one domain, five questions
./scripts/run_steering.sh --stats                      # weak spots / spaced repetition
./scripts/run_steering.sh --list | --validate
./scripts/run_app.sh                                   # Streamlit UI (Steering Mode is the default tab)
```

Answers are scored locally (instant, offline) on **Technical Accuracy 0–5** (coverage of the
ideal answer, minus 1.5 per detected trap such as "unique_ptr is ref-counted" or "a CUDA kernel
is a CNN filter") and **Steering Control 0–5** (direct opening, landing on the anchor with a
concrete metric plus a bridge, 30–150 words). `--llm` / the UI toggle adds Gemini deep grading.
Progress lives in `storage/steering_progress.json`; missed C++20/CUDA fundamentals come back the
next day.

Editing the bank: change `bank_source/d*.py` (or `pivot_revisions.py`), then run
`python3 scripts/build_resume_bank.py`. A test fails if the committed JSON is stale.

Speed: Steering Mode never imports ChromaDB/Gemini; the Classic coach now caches resume
parsing and renders only the selected section. Set `GEMINI_THINKING_LEVEL=low` for faster
Gemini generation and grading.

## Voice interview (Google-Meet style call)

A real-time spoken mock interview in the browser: lobby ("Ready to join?") with camera preview,
an interviewer tile that speaks, live captions, transcript, coach notes and a scorecard.

Voice runs on a separate local server from the written coach. Start it with the command below,
then open **Open voice interview ↗** in the coach or go directly to <http://127.0.0.1:8790>.
Allow microphone access (camera is optional), click **Join now**, and answer aloud. Pause when
you finish; you don’t need to press Send. To hear the question again, say “repeat that.”

With follow-ups on, the local interviewer stays on the same question for one probe, even
after a weak answer. It uses cues such as memory bandwidth, throughput, ownership, or
testing to choose a follow-up; if it has no clear cue, it asks for a concrete first step.
Reviewed scenarios replace some bank prompts without changing what the initial question
tests. The written coach is unchanged. Adaptive probes are recorded but are not scored
against the bank's scripted follow-up answer.

```bash
./scripts/run_interview_call.sh            # starts http://127.0.0.1:8790 and opens the browser
./scripts/run_interview_call.sh --stop
```

Click **Join now** and just talk. The interviewer opens with a random question from the
312-question bank (spaced-repetition aware) and understands spoken steering:
"ask me about CUDA", "let's switch to behavioural", "repeat that", "skip", "how did I do?",
"let me think", "let's end the interview". Every answer is graded (Technical Accuracy /
Steering Control); the follow-up from the bank is asked once; weak spots return first next time.

| Engine | How it works | Needs |
|---|---|---|
| **Gemini Live** | Browser mic → local server → Gemini Live native audio (speech-to-speech, its own VAD, barge-in). Questions still come from the bank via a tool call; answers are graded locally. | `GEMINI_API_KEY` in `interview/.env` (newest Live model auto-detected) |
| **Local GPU** | faster-whisper (large-v3-turbo, or small.en when VRAM is tight) → interviewer brain → Kokoro TTS, all on the laptop GPU. Optional Gemini text reactions when a key is set. | NVIDIA GPU; falls back to CPU / browser speech |

Measured on an RTX 3050 Laptop (4 GB): Kokoro first audio ~70–120 ms, Whisper turbo ~450 ms per
chunk, transcribed *while you talk* (at each pause), so the interviewer starts ~0.1 s after the
"patience" silence (default 1.1 s, adjustable in the lobby). Talk over the interviewer to
interrupt; if it cut in while you were only pausing, it stops, merges the rest into the same
answer and waits longer for the rest of that question. Headphones give the cleanest audio.

Code: `flow_15_voice_brain.py` (conversation + intents), `flow_16_speech.py` (Whisper/Kokoro),
`flow_17_gemini_live.py` (Live bridge + model discovery), `flow_18_voice_server.py` (FastAPI +
WebSocket), `voice_static/` (UI + AudioWorklets). Optional shared site-packages trees can be
supplied through `INTERVIEW_GPU_SITE`, `INTERVIEW_CPU_SITE` or `INTERVIEW_EXTRA_SITE_DIRS`;
Kokoro lives in `~/.local/share/interview-coach/pylibs` (override with `INTERVIEW_VOICE_LIBS`).
