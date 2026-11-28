"""Local GPU speech: faster-whisper speech-to-text and Kokoro text-to-speech.

Both engines load lazily, warm up once in a background thread at server start, and are
serialised with a lock (one GPU, one interview). Everything degrades gracefully: if a package
or CUDA is missing, `available()` is False and the browser falls back to its built-in speech.

Env knobs:
  INTERVIEW_STT_MODEL    faster-whisper model (default: auto - large-v3-turbo when >= 2.4 GB of
                         VRAM is free, else small.en; the 4 GB laptop GPU is shared with TTS)
  INTERVIEW_STT_DEVICE   cuda | cpu (default: cuda when available)
  INTERVIEW_STT_COMPUTE  ctranslate2 compute type (default: int8_float16 on GPU, int8 on CPU)
  INTERVIEW_TTS_DEVICE   cuda | cpu (default: cuda when available)
  INTERVIEW_TTS_SPEED    speaking rate (default: 1.08)
"""

from __future__ import annotations

import importlib.util
import logging
import os
import re
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass

log = logging.getLogger("interview.speech")

STT_SAMPLE_RATE = 16_000
TTS_SAMPLE_RATE = 24_000

# Biases Whisper toward the vocabulary these interviews actually use.
_VOCAB_PROMPT = (
    "Technical interview. CUDA, C++20, RAII, unique_ptr, shared_ptr, noexcept, std::move, "
    "warp, __syncthreads, KV-cache, vLLM, llama.cpp, GGUF, AWQ, Slurm, GRPO, RLVR, PPO, "
    "Kalman filter, CFAR, Hungarian algorithm, FMCW radar, Aptiv, ArchiMind, fdv, ONNX, "
    "MobileCLIP, SmolVLA, Tree-sitter, ChromaDB, RAG, FastAPI, Blelloch scan, Nsight Compute."
)
# Whisper's well-known hallucinations on near-silence.
_HALLUCINATIONS = {
    "thank you.",
    "thanks for watching!",
    "thank you for watching.",
    "you",
    ".",
    "bye.",
    "thanks for watching.",
    "i'll see you next time.",
    "subtitles by the amara.org community",
}

PERSONA_VOICES: dict[str, str] = {
    "recruiter": "af_heart",
    "hiring_manager": "af_bella",
    "swe": "am_michael",
    "ml_researcher": "bf_emma",
    "principal": "bm_george",
}


def _free_vram_mb() -> int:
    try:
        import torch

        free, _total = torch.cuda.mem_get_info()
        return int(free // 2**20)
    except Exception:
        return 0


def _release_torch_cache() -> None:
    """Kokoro (torch) and Whisper (ctranslate2) share one small GPU: hand cached blocks back."""
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def _cuda_ok() -> bool:
    try:
        import torch

        return bool(torch.cuda.is_available())
    except Exception:
        return False


def _has(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


# ----------------------------------------------------------------------------- STT


@dataclass
class Transcript:
    text: str
    seconds: float
    audio_seconds: float


class SpeechToText:
    def __init__(
        self, model: str | None = None, device: str | None = None, compute_type: str | None = None
    ) -> None:
        self.model_name = model or os.getenv("INTERVIEW_STT_MODEL", "auto")
        self.device = (
            device or os.getenv("INTERVIEW_STT_DEVICE") or ("cuda" if _cuda_ok() else "cpu")
        )
        default_compute = "int8_float16" if self.device == "cuda" else "int8"
        self.compute_type = compute_type or os.getenv("INTERVIEW_STT_COMPUTE", default_compute)
        self._model = None
        self._lock = threading.Lock()
        self.error: str | None = None

    @staticmethod
    def available() -> bool:
        return _has("faster_whisper")

    @property
    def ready(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        with self._lock:
            if self._model is not None:
                return
            from faster_whisper import WhisperModel

            started = time.perf_counter()
            if self.model_name == "auto":
                free = _free_vram_mb() if self.device == "cuda" else 0
                # turbo ~1.6 GB with workspace + ~0.7 GB reserved for Kokoro
                self.model_name = "large-v3-turbo" if free >= 2400 else "small.en"
                log.info("STT auto-select: %s (free VRAM %d MB)", self.model_name, free)
            try:
                self._model = WhisperModel(
                    self.model_name, device=self.device, compute_type=self.compute_type
                )
            except Exception as exc:  # e.g. missing cuDNN -> retry on CPU
                if self.device != "cuda":
                    raise
                log.warning("STT on CUDA failed (%s); falling back to CPU small.en", exc)
                self.device, self.compute_type, self.model_name = "cpu", "int8", "small.en"
                self._model = WhisperModel(self.model_name, device="cpu", compute_type="int8")
            log.info(
                "STT %s on %s ready in %.1fs",
                self.model_name,
                self.device,
                time.perf_counter() - started,
            )

    def warmup(self) -> None:
        import numpy as np

        self.load()
        # Noise (not silence) so the encoder really runs and allocates its GPU workspace now.
        noise = np.random.default_rng(0).standard_normal(STT_SAMPLE_RATE * 2) * 0.05
        self.transcribe_array(noise.astype(np.float32))

    def _recover(self, exc: Exception, audio) -> list[str]:
        """GPU OOM ladder: free torch cache + retry -> small.en on GPU -> small.en on CPU."""
        from faster_whisper import WhisperModel

        log.warning("STT %s on %s failed (%s); recovering", self.model_name, self.device, exc)
        _release_torch_cache()
        try:
            return self._run(audio)
        except RuntimeError:
            pass
        if self.model_name != "small.en":
            try:
                self._model = None
                _release_torch_cache()
                self._model = WhisperModel(
                    "small.en", device="cuda", compute_type=self.compute_type
                )
                self.model_name = "small.en"
                return self._run(audio)
            except RuntimeError as exc2:
                log.warning("small.en on GPU failed too (%s)", exc2)
        self.device, self.compute_type, self.model_name = "cpu", "int8", "small.en"
        self._model = WhisperModel("small.en", device="cpu", compute_type="int8")
        log.warning("STT now on CPU small.en")
        return self._run(audio)

    def _run(self, audio) -> list[str]:
        segments, _info = self._model.transcribe(
            audio,
            language="en",
            beam_size=1,
            vad_filter=False,
            condition_on_previous_text=False,
            without_timestamps=True,
            initial_prompt=_VOCAB_PROMPT,
            temperature=0.0,  # one greedy pass; the default fallback ladder re-decodes up to 6x
        )
        return [s.text for s in segments if s.no_speech_prob < 0.6]

    def transcribe_pcm16(self, pcm: bytes) -> Transcript:
        import numpy as np

        audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        return self.transcribe_array(audio)

    def transcribe_array(self, audio) -> Transcript:
        import numpy as np

        self.load()
        started = time.perf_counter()
        seconds = len(audio) / STT_SAMPLE_RATE
        if seconds < 0.25 or float(np.sqrt(np.mean(audio**2))) < 0.003:
            return Transcript("", 0.0, seconds)
        with self._lock:
            try:
                parts = self._run(audio)
            except RuntimeError as exc:  # CUDA OOM on a shared 4 GB GPU -> keep the call alive
                if self.device != "cuda":
                    raise
                parts = self._recover(exc, audio)
        text = " ".join(" ".join(parts).split())
        if text.lower() in _HALLUCINATIONS:
            text = ""
        took = time.perf_counter() - started
        log.info("stt %.1fs audio -> %.0f ms (%s)", seconds, took * 1000, self.model_name)
        return Transcript(text, took, seconds)


# ----------------------------------------------------------------------------- TTS

_SAY_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    (r"\bC\+\+(\d\d)\b", r"C plus plus \1"),
    (r"\bC\+\+", "C plus plus"),
    (r"\bstd::", "standard "),
    (r"__syncthreads\(\)?", "sync threads"),
    (r"\bunique_ptr\b", "unique pointer"),
    (r"\bshared_ptr\b", "shared pointer"),
    (r"\bweak_ptr\b", "weak pointer"),
    (r"\bnoexcept\b", "no-except"),
    (r"\bfdv\b", "F D V"),
    (r"\bGRPO\b", "G R P O"),
    (r"\bRLVR\b", "R L V R"),
    (r"\bKV\b", "K V"),
    (r"\bvLLM\b", "V L L M"),
    (r"\bllama\.cpp\b", "llama C P P"),
    (r"\bGGUF\b", "G G U F"),
    (r"\bCFAR\b", "C FAR"),
    (r"\bO\(([^)]+)\)", r"order \1"),
    (r"(\d)x\b", r"\1 times"),
    (r"\be\.g\.", "for example"),
    (r"\bi\.e\.", "that is"),
    (r"\s+-\s+", ", "),
    (r"[*_`#>]", ""),
)


def normalize_for_speech(text: str) -> str:
    for pattern, repl in _SAY_REPLACEMENTS:
        text = re.sub(pattern, repl, text)
    return " ".join(text.split())


class TextToSpeech:
    def __init__(self, device: str | None = None) -> None:
        self.device = (
            device or os.getenv("INTERVIEW_TTS_DEVICE") or ("cuda" if _cuda_ok() else "cpu")
        )
        self.speed = float(os.getenv("INTERVIEW_TTS_SPEED", "1.08"))
        self._pipes: dict[str, object] = {}
        self._lock = threading.Lock()

    @staticmethod
    def available() -> bool:
        return _has("kokoro") and _has("torch")

    @property
    def ready(self) -> bool:
        return bool(self._pipes)

    def _pipe(self, voice: str):
        lang = voice[0]  # a = American, b = British
        if lang not in self._pipes:
            from kokoro import KPipeline

            started = time.perf_counter()
            self._pipes[lang] = KPipeline(
                lang_code=lang, device=self.device, repo_id="hexgrad/Kokoro-82M"
            )
            log.info(
                "TTS (%s) on %s ready in %.1fs", lang, self.device, time.perf_counter() - started
            )
        return self._pipes[lang]

    def warmup(self, voices: tuple[str, ...] | None = None) -> None:
        # Fetch + run every interviewer voice once so no call waits on a download.
        for voice in voices or tuple(dict.fromkeys(PERSONA_VOICES.values())):
            for _ in self.stream("Ready.", voice):
                pass

    def stream(self, text: str, voice: str = "am_michael") -> Iterator[bytes]:
        """Yield PCM16 mono 24 kHz chunks, one per sentence-ish piece, as soon as each is ready."""
        import numpy as np

        spoken = normalize_for_speech(text)
        if not spoken:
            return
        with self._lock:
            pipe = self._pipe(voice)
            try:
                for _graphemes, _phonemes, audio in pipe(
                    spoken, voice=voice, speed=self.speed, split_pattern=r"(?<=[.!?;:])\s+"
                ):
                    if audio is None:
                        continue
                    samples = (
                        audio.detach().cpu().numpy()
                        if hasattr(audio, "detach")
                        else np.asarray(audio)
                    )
                    yield (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
            finally:
                if self.device == "cuda":
                    _release_torch_cache()


# ----------------------------------------------------------------------------- bundle


class SpeechEngines:
    """Shared, lazily warmed engines for the server process."""

    def __init__(self) -> None:
        self.stt = SpeechToText() if SpeechToText.available() else None
        self.tts = TextToSpeech() if TextToSpeech.available() else None
        self.status: dict[str, str] = {
            "stt": "loading" if self.stt else "unavailable",
            "tts": "loading" if self.tts else "unavailable",
        }

    def warm_async(self) -> threading.Thread:
        def run() -> None:
            for name, engine in (("stt", self.stt), ("tts", self.tts)):
                if engine is None:
                    continue
                try:
                    engine.warmup()
                    self.status[name] = "ready"
                except Exception as exc:
                    log.exception("%s warmup failed", name)
                    self.status[name] = f"error: {exc}"[:200]
                    if name == "stt":
                        self.stt = None
                    else:
                        self.tts = None

        thread = threading.Thread(target=run, name="speech-warmup", daemon=True)
        thread.start()
        return thread

    def describe(self) -> dict[str, object]:
        return {
            "stt": self.status["stt"],
            "stt_model": f"{self.stt.model_name} ({self.stt.device})" if self.stt else None,
            "tts": self.status["tts"],
            "tts_device": self.tts.device if self.tts else None,
        }
