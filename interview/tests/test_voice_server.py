"""End-to-end tests of the voice interview server without GPU models or network.

`create_app(warm=False)` skips Whisper/Kokoro, so the server falls back to `say` messages
(browser speech) - the same path a laptop without the models would take.
"""

import json

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from interview_coach.flow_12_resume_bank import load_bank


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("STEERING_PROGRESS_PATH", str(tmp_path / "progress.json"))
    from interview_coach.flow_18_voice_server import create_app

    with TestClient(create_app(warm=False)) as test_client:
        yield test_client


def receive_until(ws, kind: str, limit: int = 40) -> list[dict]:
    messages = []
    for _ in range(limit):
        message = ws.receive_json()
        messages.append(message)
        if message["type"] == kind:
            return messages
    raise AssertionError(f"no {kind!r} in {[m['type'] for m in messages]}")


def test_page_health_and_config(client) -> None:
    page = client.get("/")
    assert page.status_code == 200 and "Ready to join?" in page.text
    assert client.get("/static/meet.js").status_code == 200
    assert client.get("/static/worklets.js").status_code == 200
    assert client.get("/api/health").json()["questions"] >= 300
    config = client.get("/api/config").json()
    assert {p["key"] for p in config["personas"]} >= {"recruiter", "principal"}
    assert len(config["domains"]) == 12
    assert config["gemini"]["key"] is False and config["gemini"]["text_model"] is None


def test_local_interview_end_to_end(client) -> None:
    bank = load_bank()
    with client.websocket_connect("/ws/interview") as ws:
        ws.send_text(
            json.dumps(
                {
                    "type": "start",
                    "mode": "local",
                    "persona": "principal",
                    "domain": "cuda_gpu",
                    "followups": True,
                }
            )
        )
        opening = receive_until(ws, "say")
        question = next(m for m in opening if m["type"] == "question")["question"]
        assert question["domain"] == "cuda_gpu"
        assert question["text"] in opening[-1]["text"]
        q = bank.by_id[question["id"]]

        ws.send_text(
            json.dumps({"type": "text", "text": q.direct_answer_30s + " " + q.steering_pivot})
        )
        graded = receive_until(ws, "say")
        score = next(m for m in graded if m["type"] == "score")["entry"]
        assert score["question_id"] == q.id and score["technical_accuracy"] >= 4
        probe_text = graded[-1]["text"]
        assert "?" in probe_text
        assert not any(m["type"] == "question" for m in graded)

        ws.send_text(json.dumps({"type": "text", "text": "okay, ask me about Kalman filters"}))
        switched = receive_until(ws, "say")
        assert (
            next(m for m in switched if m["type"] == "question")["question"]["domain"]
            == "radar_tracking"
        )

        ws.send_text(json.dumps({"type": "end"}))
        ended = receive_until(ws, "say")
        summary = next(m for m in ended if m["type"] == "summary")["summary"]
        assert summary["answered"] == 1


def test_live_mode_without_key_falls_back(client) -> None:
    with client.websocket_connect("/ws/interview") as ws:
        ws.send_text(json.dumps({"type": "start", "mode": "live", "persona": "swe"}))
        message = ws.receive_json()
        assert message["type"] == "error" and message["fallback"] == "local"
        assert "GEMINI_API_KEY" in message["text"]


def test_local_probe_stays_on_topic_and_can_be_repeated(client) -> None:
    with client.websocket_connect("/ws/interview") as ws:
        ws.send_json({"type": "start", "mode": "local", "domain": "cuda_gpu", "followups": True})
        receive_until(ws, "say")
        ws.send_json({"type": "text", "text": "I would look around first and see what happens."})
        turn = receive_until(ws, "say")
        assert not any(m["type"] == "question" for m in turn)
        assert turn[-1]["text"].endswith("?")
        ws.send_json({"type": "text", "text": "Could you repeat that?"})
        repeated = receive_until(ws, "say")[-1]["text"]
        assert repeated.endswith(turn[-1]["text"].rsplit(". ", 1)[-1])
