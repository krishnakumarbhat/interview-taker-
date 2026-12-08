"""Voice interview server: Google-Meet-style call UI + WebSocket audio pipeline.

    python -m interview_coach.flow_18_voice_server        # http://127.0.0.1:8790

Modes (chosen in the lobby):
  live   Gemini Live native audio (needs GEMINI_API_KEY) - fastest, most human.
  local  Local GPU: faster-whisper STT -> interviewer brain (+ optional Gemini reactions)
         -> Kokoro TTS. Falls back to the browser's own speech APIs if a model is missing.

WebSocket protocol (/ws/interview):
  client -> server  JSON {"type": "start", mode, persona, domain, curveball, followups}
                    binary PCM16 mono 16 kHz mic audio
                    JSON speech_start | pause | speech_end | barge_in | text | skip | end
  server -> client  binary PCM16 mono 24 kHz interviewer audio
                    JSON caption | question | score | state | interrupt | tts_end | say |
                         summary | latency | notice | error
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from interview_coach.flow_12_resume_bank import BankQuestion, load_bank
from interview_coach.flow_13_steering import PERSONAS, ProgressStore, SteeringSession
from interview_coach.flow_15_voice_brain import InterviewBrain, Reply, split_sentences
from interview_coach.flow_16_speech import PERSONA_VOICES, SpeechEngines
from interview_coach.flow_17_gemini_live import (
    GeminiReactor,
    LiveBridge,
    ModelChoice,
    _question_payload,
    api_key,
    discover_models,
)

log = logging.getLogger("interview.server")
STATIC_DIR = Path(__file__).with_name("voice_static")


class AppState:
    def __init__(self, warm: bool = True) -> None:
        self.bank = load_bank()
        self.progress = ProgressStore()
        self.engines = SpeechEngines() if warm else _NoEngines()
        self.models = ModelChoice(error="discovering")
        self._models_ready = threading.Event()
        if warm:
            self.engines.warm_async()
        threading.Thread(target=self._discover, daemon=True, name="gemini-discover").start()

    def _discover(self) -> None:
        self.models = discover_models()
        self._models_ready.set()
        log.info(
            "gemini models: live=%s text=%s err=%s",
            self.models.live,
            self.models.text,
            self.models.error,
        )

    def config(self) -> dict[str, Any]:
        self._models_ready.wait(timeout=4)
        return {
            "personas": [
                {"key": p.key, "label": p.label, "framing": p.framing} for p in PERSONAS.values()
            ],
            "domains": [
                {"id": d.id, "title": d.title, "count": len(d.questions)}
                for d in self.bank.domains.values()
            ],
            "total_questions": len(self.bank.by_id),
            "gemini": {
                "key": bool(api_key()),
                "live_model": self.models.live,
                "text_model": self.models.text if api_key() else None,
                "error": self.models.error,
            },
            "speech": self.engines.describe(),
        }


class _NoEngines:
    stt = None
    tts = None

    def describe(self) -> dict[str, object]:
        return {"stt": "disabled", "stt_model": None, "tts": "disabled", "tts_device": None}


# ----------------------------------------------------------------------------- local call


class LocalCall:
    """One interview over the local GPU pipeline."""

    def __init__(self, ws, state: AppState, brain: InterviewBrain) -> None:
        self.ws = ws
        self.state = state
        self.brain = brain
        self.voice = PERSONA_VOICES.get(brain.persona_key, "am_michael")
        self._audio = bytearray()  # speech since the last committed chunk
        self._committed: list[asyncio.Task[str]] = []
        self._background: set[asyncio.Task[object]] = set()  # strong refs: avoid GC mid-flight
        self._in_speech = False
        self._turn_lock = asyncio.Lock()
        self._speak_task: asyncio.Task[None] | None = None
        self._cancel_speech = threading.Event()
        self._speech_started_at = 0.0
        self._reply_started_at = 0.0
        self._reply_retractable = False  # reply reacted to an answer the candidate may continue

    async def send_json(self, payload: dict[str, Any]) -> None:
        await self.ws.send_text(json.dumps(payload, default=str))

    # ---------------------------------------------------------------- speaking

    async def speak(self, reply: Reply) -> None:
        self._reply_started_at = time.perf_counter()
        self._reply_retractable = (
            bool(getattr(self.brain, "_last_utterance", "")) and not reply.ended
        )
        if reply.result is not None and self.brain.results:
            await self.send_json({"type": "score", "entry": self.brain.results[-1]})
        if reply.followup_score is not None and self.brain.results:
            await self.send_json(
                {
                    "type": "followup_score",
                    "score": reply.followup_score,
                    "entry": self.brain.results[-1],
                }
            )
        if reply.question is not None:
            await self.send_json(
                {
                    "type": "question",
                    "question": _question_payload(reply.question, text=reply.question_text),
                }
            )
        await self.send_json(
            {"type": "caption", "role": "interviewer", "text": reply.text, "final": True}
        )
        if reply.ended:
            await self.send_json({"type": "summary", "summary": self.brain.summary()})
        tts = self.state.engines.tts
        if tts is None or self.state.engines.describe()["tts"] != "ready":
            await self.send_json({"type": "say", "text": reply.text, "voice": self.voice})
            return
        self._cancel_speech.clear()
        await self.send_json({"type": "state", "state": "speaking"})
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[bytes | None] = asyncio.Queue()
        started = time.perf_counter()

        def produce() -> None:
            try:
                for sentence in split_sentences(reply.text):
                    for chunk in tts.stream(sentence, self.voice):
                        if self._cancel_speech.is_set():
                            return
                        loop.call_soon_threadsafe(queue.put_nowait, chunk)
                    if self._cancel_speech.is_set():
                        return
            except Exception as exc:  # keep the call alive; browser speaks instead
                log.exception("tts failed")
                loop.call_soon_threadsafe(
                    queue.put_nowait, json.dumps({"tts_error": str(exc)}).encode()
                )
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        threading.Thread(target=produce, daemon=True, name="tts").start()
        first = True
        while True:
            chunk = await queue.get()
            if chunk is None:
                break
            if chunk.startswith(b'{"tts_error"'):
                await self.send_json({"type": "say", "text": reply.text, "voice": self.voice})
                break
            if first:
                first = False
                await self.send_json(
                    {
                        "type": "latency",
                        "tts_first_ms": round((time.perf_counter() - started) * 1000),
                    }
                )
            await self.ws.send_bytes(chunk)
        await self.send_json({"type": "tts_end"})

    def _start_speaking(self, reply: Reply) -> None:
        self._speak_task = asyncio.create_task(self.speak(reply))

    async def barge_in(self) -> None:
        self._cancel_speech.set()
        await self.send_json({"type": "interrupt"})

    async def _candidate_cut_in(self) -> None:
        """Candidate spoke over us. Within 2.5 s of our reply starting, they hadn't finished:
        stop talking, withdraw the reply and merge what they say into the same answer."""
        speaking = self._speak_task is not None and not self._speak_task.done()
        recent = time.perf_counter() - self._reply_started_at < 2.5
        retract = self._reply_retractable and recent
        self._reply_retractable = False  # consume: barge_in and speech_start both arrive
        if speaking:
            await self.barge_in()
        if retract:
            await self._retract()

    async def _retract(self) -> None:
        """Candidate was only pausing: undo the reply and keep collecting the same answer."""
        if await asyncio.to_thread(self.brain.reopen_last):
            payload = {"type": "retract"}
            if self.brain.current is not None:
                payload["question"] = _question_payload(
                    self.brain.current, text=self.brain.current_question_text
                )
            await self.send_json(payload)

    # ---------------------------------------------------------------- listening

    async def _transcribe(self, pcm: bytes) -> str:
        stt = self.state.engines.stt
        if stt is None or not pcm:
            return ""
        result = await asyncio.to_thread(stt.transcribe_pcm16, pcm)
        return result.text

    def _commit_chunk(self) -> None:
        """At a natural pause, start transcribing what we have - pipelines long answers."""
        if len(self._audio) < 16_000 * 2 * 1.2:  # <1.2 s: wait for more
            return
        pcm, self._audio = bytes(self._audio), bytearray()
        self._committed.append(asyncio.create_task(self._transcribe(pcm)))
        self._spawn(self._send_interim())

    def _spawn(self, coro) -> None:
        task = asyncio.create_task(coro)
        self._background.add(task)
        task.add_done_callback(self._background.discard)

    async def _send_interim(self) -> None:
        done = []
        for task in list(self._committed):
            try:
                done.append(await task)
            except Exception:  # reported once by _finish_utterance
                return
        text = " ".join(t for t in done if t)
        if text and self._in_speech:
            await self.send_json({"type": "caption", "role": "you", "text": text, "final": False})

    async def on_audio(self, data: bytes) -> None:
        if self._in_speech:
            self._audio.extend(data)
            if len(self._audio) > 16_000 * 2 * 25:  # never let one chunk exceed 25 s
                self._commit_chunk()

    async def on_control(self, message: dict[str, Any]) -> None:
        kind = message.get("type")
        if kind == "speech_start":
            self._in_speech = True
            self._speech_started_at = time.perf_counter()
            self._audio = bytearray()
            self._committed = []
            await self._candidate_cut_in()
        elif kind == "pause":
            self._commit_chunk()
        elif kind == "speech_end":
            self._in_speech = False
            tail, self._audio = bytes(self._audio), bytearray()
            committed, self._committed = self._committed, []
            self._spawn(self._finish_utterance(committed, tail, time.perf_counter()))
        elif kind == "barge_in":
            await self._candidate_cut_in()
        elif kind == "text":
            text = str(message.get("text", "")).strip()
            if text:
                await self.handle_text(text)
        elif kind == "skip":
            await self.handle_text("skip", echo=False)
        elif kind == "end":
            await self.handle_text("end the interview", echo=False)

    async def _finish_utterance(
        self, committed: list[asyncio.Task[str]], tail: bytes, ended_at: float
    ) -> None:
        try:
            parts = [await t for t in committed] + [await self._transcribe(tail)]
        except Exception as exc:
            log.exception("stt failed")
            await self.send_json({"type": "notice", "text": f"Speech recognition failed: {exc}"})
            return
        text = " ".join(p for p in parts if p).strip()
        if not text:
            await self.send_json({"type": "caption", "role": "you", "text": "", "final": True})
            await self.send_json({"type": "state", "state": "listening"})
            return
        await self.send_json(
            {"type": "latency", "stt_ms": round((time.perf_counter() - ended_at) * 1000)}
        )
        await self.handle_text(text)

    async def handle_text(self, text: str, echo: bool = True) -> None:
        async with self._turn_lock:
            if echo:
                await self.send_json(
                    {"type": "caption", "role": "you", "text": text, "final": True}
                )
            await self.send_json({"type": "state", "state": "thinking"})
            started = time.perf_counter()
            reply = await asyncio.to_thread(self.brain.handle, text)
            await self.send_json(
                {"type": "latency", "brain_ms": round((time.perf_counter() - started) * 1000)}
            )
            if self._in_speech and not reply.ended:
                # They started talking again while we were thinking: stay quiet and keep listening.
                if getattr(self.brain, "_last_utterance", ""):
                    await self._retract()
                await self.send_json({"type": "state", "state": "listening"})
                return
            if self._speak_task and not self._speak_task.done():
                self._cancel_speech.set()
                with contextlib.suppress(Exception):
                    await self._speak_task
            self._start_speaking(reply)

    async def open(self) -> None:
        reply = await asyncio.to_thread(self.brain.opening)
        self._start_speaking(reply)


# ----------------------------------------------------------------------------- app


def create_app(warm: bool = True) -> FastAPI:
    state = AppState(warm=warm)
    app = FastAPI(title="Interview Call")
    app.state.interview = state
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "meet.html", headers={"Cache-Control": "no-cache"})

    @app.get("/api/config")
    async def config() -> JSONResponse:
        return JSONResponse(await asyncio.to_thread(state.config))

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {"ok": True, "questions": len(state.bank.by_id), **state.engines.describe()}

    @app.get("/api/progress")
    async def progress() -> JSONResponse:
        return JSONResponse(state.progress.weak_spots(state.bank))

    @app.websocket("/ws/interview")
    async def interview(ws: WebSocket) -> None:
        await ws.accept()
        try:
            start = json.loads(await ws.receive_text())
        except (WebSocketDisconnect, ValueError):
            return
        persona = start.get("persona") if start.get("persona") in PERSONAS else "swe"
        domain = start.get("domain") if start.get("domain") in state.bank.domains else None
        session = SteeringSession(state.bank, state.progress)
        reactor = None
        if (
            start.get("mode") == "local"
            and api_key()
            and state.models.text
            and start.get("llm", True)
        ):
            with contextlib.suppress(Exception):
                reactor = GeminiReactor(state.models.text)
        brain = InterviewBrain(
            session,
            persona,
            domain,
            curveball=bool(start.get("curveball")),
            reactor=reactor,
            ask_followups=bool(start.get("followups", True)),
        )

        async def send_json(payload: dict[str, Any]) -> None:
            await ws.send_text(json.dumps(payload, default=str))

        if start.get("mode") == "live":
            await _run_live(ws, state, brain, send_json)
            return

        call = LocalCall(ws, state, brain)
        await send_json(
            {
                "type": "state",
                "state": "connected",
                "mode": "local",
                "speech": state.engines.describe(),
                "reactor": state.models.text if reactor else None,
            }
        )
        await call.open()
        try:
            while True:
                message = await ws.receive()
                if message.get("type") == "websocket.disconnect":
                    break
                if message.get("bytes") is not None:
                    await call.on_audio(message["bytes"])
                elif message.get("text"):
                    await call.on_control(json.loads(message["text"]))
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            call._cancel_speech.set()

    return app


async def _run_live(ws, state: AppState, brain: InterviewBrain, send_json) -> None:
    if not api_key() or not state.models.live:
        await send_json(
            {
                "type": "error",
                "fallback": "local",
                "text": "Gemini Live needs GEMINI_API_KEY (and a Live-capable model). "
                f"Details: {state.models.error or 'no live model found'}",
            }
        )
        return
    bridge = LiveBridge(brain, state.models.live, send_json, ws.send_bytes)
    runner = asyncio.create_task(bridge.run())

    async def pump() -> None:
        while True:
            message = await ws.receive()
            if message.get("type") == "websocket.disconnect":
                return
            if message.get("bytes") is not None:
                with contextlib.suppress(asyncio.QueueFull):
                    bridge.audio_in.put_nowait(message["bytes"])
                continue
            data = json.loads(message.get("text") or "{}")
            kind = data.get("type")
            if kind == "text" and data.get("text"):
                await bridge.text_in.put(str(data["text"]))
            elif kind == "skip":
                await bridge.text_in.put("Let's skip this one, please ask me the next question.")
            elif kind == "end":
                await bridge._grade_current()
                brain.phase = "ended"
                await send_json({"type": "summary", "summary": brain.summary()})
                bridge.closed.set()
                return

    pumper = asyncio.create_task(pump())
    try:
        done, _ = await asyncio.wait([runner, pumper], return_when=asyncio.FIRST_COMPLETED)
        if runner in done and runner.exception() is not None:
            exc = runner.exception()
            log.error("live session failed: %r", exc)
            await send_json(
                {
                    "type": "error",
                    "fallback": "local",
                    "text": f"Gemini Live failed ({type(exc).__name__}: {str(exc)[:200]}). "
                    "Switch to Local GPU mode.",
                }
            )
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        bridge.closed.set()
        for task in (runner, pumper):
            task.cancel()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Voice interview (Google-Meet style)")
    parser.add_argument("--host", default=os.getenv("INTERVIEW_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("INTERVIEW_PORT", "8790")))
    parser.add_argument("--no-warm", action="store_true", help="don't preload GPU speech models")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    import uvicorn

    uvicorn.run(
        create_app(warm=not args.no_warm),
        host=args.host,
        port=args.port,
        log_level="info",
        ws_max_size=4 * 1024 * 1024,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["BankQuestion", "create_app", "main"]
