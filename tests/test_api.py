"""Integration tests for the FastAPI HTTP server."""

from __future__ import annotations

from fastapi.testclient import TestClient

from financial_agent.api.server import create_app
from financial_agent.config import Settings


def test_health_and_demo_endpoints() -> None:
    app = create_app(settings=Settings.model_validate({"demo_mode": True}))
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["demo_mode"] is True

    ask_resp = client.post(
        "/ask",
        json={"thread_id": "t-1", "question": "Compare gold and bitcoin"},
    )
    assert ask_resp.status_code == 200
    body = ask_resp.json()
    assert body["thread_id"] == "t-1"
    assert body["result"]["intent"] == "multi"
    assert set(body["result"]["quotes"].keys()) == {"gold", "btc"}
    assert body["result"]["is_demo"] is True

    # Backwards-compatible /analyze alias documented in original README
    analyze_resp = client.post(
        "/analyze",
        json={"question": "یک تحلیل اقتصادی بده"},
    )
    assert analyze_resp.status_code == 200
    assert analyze_resp.json()["thread_id"] == "default"
    assert analyze_resp.json()["result"]["intent"] == "analysis"

    # Existing thread status
    status_resp = client.get("/status/t-1")
    assert status_resp.status_code == 200
    assert status_resp.json()["thread_id"] == "t-1"

    # Unknown thread returns 404
    missing_resp = client.get("/status/non-existent-thread")
    assert missing_resp.status_code == 404


def test_ask_rejects_empty_question() -> None:
    app = create_app(settings=Settings.model_validate({"demo_mode": True}))
    client = TestClient(app)

    resp = client.post("/ask", json={"thread_id": "t-2", "question": "   "})
    assert resp.status_code == 422


def test_per_request_demo_flag_works_without_openai_key() -> None:
    app = create_app(settings=Settings.model_validate({"demo_mode": False}))
    client = TestClient(app)

    resp = client.post(
        "/ask",
        json={"thread_id": "t-demo", "question": "Gold price?", "demo": True},
    )
    assert resp.status_code == 200
    assert resp.json()["result"]["is_demo"] is True
    assert "gold" in resp.json()["result"]["quotes"]
