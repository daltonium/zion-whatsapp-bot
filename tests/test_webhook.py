import asyncio
import hmac
import json
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from app import webhook
from app.config import Settings
from app.whatsapp import send
from main import app

client = TestClient(app)


@pytest.fixture
def settings(monkeypatch):
    config = Settings(app_name="test", app_env="testing", debug=False, log_level="INFO",
                      whatsapp_phone_number_id="123", whatsapp_verify_token="verify",
                      whatsapp_access_token="fake", meta_app_secret="secret", graph_api_version="v25.0")
    monkeypatch.setattr(webhook, "get_settings", lambda: config)
    monkeypatch.setenv("WHATSAPP_TEST_RECIPIENT", "919999999999")
    webhook._seen.clear()
    return config


def post(messages, phone="123"):
    value = {"metadata": {"phone_number_id": phone}, "messages": messages}
    body = json.dumps({"object": "whatsapp_business_account", "entry": [
        {"changes": [{"field": "messages", "value": value}]}]}).encode()
    sig = hmac.digest(b"secret", body, "sha256").hex()
    return client.post("/webhook", content=body, headers={"X-Hub-Signature-256": "sha256="+sig})


def test_verification(settings):
    assert client.get("/health").status_code == 200
    assert client.get("/webhook").status_code == 403
    assert client.get("/webhook?hub.mode=subscribe&hub.verify_token=verify&hub.challenge=42").text == "42"
    assert client.post("/webhook", json={}).status_code == 403


def test_delivery(settings, monkeypatch):
    mock = AsyncMock()
    monkeypatch.setattr(webhook, "send", mock)
    msg = {"id": "a", "from": "919999999999", "type": "text", "text": {"body": "Hi"}}
    assert post([msg], "456").status_code == 200
    assert post([dict(msg, **{"from": "918888888888"})]).status_code == 200
    assert post([]).status_code == 200
    mock.assert_not_called()
    assert post([msg, msg]).status_code == 200
    assert post([msg]).status_code == 200
    mock.assert_awaited_once()
    assert mock.await_args.args[2]["interactive"]["type"] == "button"


def test_api_client(settings):
    calls = []

    def fake(request):
        calls.append(request)
        assert request.headers["authorization"] == "Bearer fake"
        assert request.url.path == "/v25.0/123/messages"
        return httpx.Response(429 if len(calls) == 1 else 200, headers={"Retry-After": "0"})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(fake)) as http:
            await send(http, settings, {"type": "text"})

    asyncio.run(run())
    assert len(calls) == 2
