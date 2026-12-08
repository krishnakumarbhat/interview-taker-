"""Offline tests for the Gemini Live bridge (no API key / network needed)."""

import asyncio
from types import SimpleNamespace

import pytest

genai = pytest.importorskip("google.genai")
from google.genai import types  # noqa: E402

from interview_coach import flow_17_gemini_live as live  # noqa: E402
from interview_coach.flow_12_resume_bank import load_bank  # noqa: E402
from interview_coach.flow_13_steering import ProgressStore, SteeringSession  # noqa: E402
from interview_coach.flow_15_voice_brain import InterviewBrain  # noqa: E402


@pytest.fixture
def bridge(tmp_path):
    bank = load_bank()
    brain = InterviewBrain(SteeringSession(bank, ProgressStore(tmp_path / "p.json"), seed=2),
                           "principal", seed=2)
    sent: list[dict] = []

    async def send_json(payload):
        sent.append(payload)

    async def send_audio(_data):
        return None

    b = live.LiveBridge(brain, "fake-live-model", send_json, send_audio, key="test-key")
    b.sent = sent
    return b


def test_session_config_is_valid_for_the_sdk(bridge, monkeypatch) -> None:
    captured = {}

    class FakeLive:
        def connect(self, *, model, config):
            captured["model"], captured["config"] = model, config
            raise ConnectionError("offline test")

    class FakeClient:
        def __init__(self, api_key):
            self.aio = SimpleNamespace(live=FakeLive())

    monkeypatch.setattr(genai, "Client", FakeClient)
    with pytest.raises(ConnectionError):
        asyncio.run(bridge.run())
    config = captured["config"]
    assert isinstance(config, types.LiveConnectConfig)
    assert captured["model"] == "fake-live-model"
    assert config.response_modalities == [types.Modality.AUDIO]
    names = {f.name for f in config.tools[0].function_declarations}
    assert names == {"get_next_question", "end_interview"}
    assert config.input_audio_transcription is not None
    assert config.speech_config.voice_config.prebuilt_voice_config.voice_name == "Charon"
    instruction = config.system_instruction
    assert "get_next_question" in instruction
    assert "realistic engineering decision or debugging scenario" in instruction
    assert "specific choice or assumption" in instruction
    assert "do not read it verbatim" in instruction


def test_gemini_reactor_prompt_contract(monkeypatch) -> None:
    captured = {}

    class FakeModels:
        def generate_content(self, *, model, contents, config):
            captured["model"] = model
            captured["contents"] = contents
            captured["config"] = config
            return SimpleNamespace(text=" I see. What about expiry? ")

    class FakeClient:
        def __init__(self, api_key, http_options):
            captured["api_key"] = api_key
            captured["http_options"] = http_options
            self.models = FakeModels()

    monkeypatch.setattr(genai, "Client", FakeClient)
    reactor = live.GeminiReactor("fake-text-model", key="test-key")
    q = load_bank().questions[0]
    result = SimpleNamespace(
        technical_accuracy=4, steering_control=5, missed_terms=["latency"], traps_triggered=[]
    )

    out = reactor.react(q, "We used Redis for caching.", result, "Be rigorous.", "What about expiry?")
    assert out == "I see. What about expiry?"
    assert 'ask exactly this one question: "What about expiry?"' in captured["contents"]
    assert "Redis for caching" in captured["contents"]
    assert captured["model"] == "fake-text-model"


def test_tool_calls_pick_questions_and_grade_answers(bridge) -> None:
    async def scenario():
        first = await bridge._on_tool(SimpleNamespace(name="get_next_question", args={}))
        q = bridge.brain.current
        assert first["question"] == q.question and first["follow_up"] == q.invited_followup
        # candidate answers (input transcription), then answers the follow-up
        bridge._user_turns = [q.direct_answer_30s + " " + q.steering_pivot, q.knockout_answer]
        second = await bridge._on_tool(SimpleNamespace(name="get_next_question",
                                                       args={"topic": "Kalman filters"}))
        assert bridge.brain.current.domain == "radar_tracking"
        assert "Kalman" in second["question"]
        await bridge._on_tool(SimpleNamespace(name="end_interview", args={}))

    asyncio.run(scenario())
    kinds = [m["type"] for m in bridge.sent]
    assert kinds.count("question") == 2 and "score" in kinds and kinds[-1] == "summary"
    score = next(m for m in bridge.sent if m["type"] == "score")
    assert score["entry"]["technical_accuracy"] >= 4 and score["followup_score"] is not None
    assert bridge.brain.phase == "ended"


def test_model_discovery_without_key(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_LIVE_MODEL", raising=False)
    choice = live.discover_models()
    assert choice.live is None and choice.error == "no GEMINI_API_KEY"


def test_model_ranking_prefers_newest_native_audio(monkeypatch) -> None:
    models = [
        SimpleNamespace(name="models/gemini-2.5-flash-native-audio-preview",
                        supported_actions=["bidiGenerateContent"]),
        SimpleNamespace(name="models/gemini-3.8-live", supported_actions=["bidiGenerateContent"]),
        SimpleNamespace(name="models/gemini-3.5-transcribe-live",
                        supported_actions=["bidiGenerateContent"]),
        SimpleNamespace(name="models/gemini-3.8-flash", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-3.5-flash-lite", supported_actions=["generateContent"]),
    ]

    class FakeClient:
        def __init__(self, api_key):
            self.models = SimpleNamespace(list=lambda: models)

    monkeypatch.setattr(genai, "Client", FakeClient)
    for var in ("GEMINI_LIVE_MODEL", "GEMINI_TEXT_MODEL", "GEMINI_PRIMARY_MODEL"):
        monkeypatch.delenv(var, raising=False)
    choice = live.discover_models("key")
    assert choice.live == "gemini-3.8-live"
    assert choice.text == "gemini-3.8-flash"
