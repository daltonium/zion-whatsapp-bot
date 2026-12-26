"""Meta verification and signed WhatsApp events."""
import hmac
import json
import os
import re
from time import monotonic

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.handlers import MessageHandler
from app.message_builder import build_messages
from app.whatsapp import configured, send

router = APIRouter()
# Warm-instance deduplication only. Each part is tracked for partial sends.
_seen: dict[tuple, float] = {}


@router.get("/webhook")
async def verify(request: Request):
    params = request.query_params
    token = get_settings().whatsapp_verify_token.get_secret_value()
    supplied = params.get("hub.verify_token", "")
    if (not token or params.get("hub.mode") != "subscribe"
            or not params.get("hub.challenge")
            or not hmac.compare_digest(token.encode(), supplied.encode())):
        raise HTTPException(403, "Verification failed")
    return PlainTextResponse(params["hub.challenge"])


def objects(value):
    if isinstance(value, list):
        yield from (item for item in value if isinstance(item, dict))


def incoming(event, settings):
    allowed = os.getenv("WHATSAPP_TEST_RECIPIENT", "").strip()
    for entry in objects(event.get("entry")):
        for change in objects(entry.get("changes")):
            value = change.get("value")
            if change.get("field") != "messages" or not isinstance(value, dict):
                continue
            metadata = value.get("metadata")
            if not isinstance(metadata, dict) or metadata.get("phone_number_id") != settings.whatsapp_phone_number_id:
                continue
            for msg in objects(value.get("messages")):
                sender, mid = msg.get("from"), msg.get("id")
                if not isinstance(mid, str) or not mid:
                    continue
                if not isinstance(sender, str) or not re.fullmatch(r"[0-9]{6,15}", sender):
                    continue
                if settings.is_production or sender == allowed:
                    yield sender, mid, msg


async def deliver(client, settings, key, payload):
    now = monotonic()
    if _seen.get(key, 0) > now:
        return
    if len(_seen) >= 4096:
        _seen.pop(next(iter(_seen)))
    _seen[key] = now + 300
    try:
        await send(client, settings, payload)
    except BaseException:
        _seen.pop(key, None)
        raise


@router.post("/webhook")
async def receive(request: Request):
    settings = get_settings()
    if not configured(settings):
        raise HTTPException(503, "Messaging is not configured")
    raw = await request.body()
    secret = settings.meta_app_secret.get_secret_value().encode()
    expected = "sha256=" + hmac.digest(secret, raw, "sha256").hex()
    supplied = request.headers.get("x-hub-signature-256", "")
    if not hmac.compare_digest(expected.encode(), supplied.encode()):
        raise HTTPException(403, "Invalid signature")
    try:
        event = json.loads(raw)
    except (ValueError, UnicodeError):
        raise HTTPException(400, "Invalid JSON") from None
    if not isinstance(event, dict) or event.get("object") != "whatsapp_business_account":
        raise HTTPException(400, "Unexpected event")

    bot = MessageHandler()
    async with httpx.AsyncClient(timeout=settings.http_timeout, trust_env=False) as client:
        for sender, mid, msg in incoming(event, settings):
            response = bot.handle_message(msg)
            if response is None:
                continue
            payloads = build_messages(sender, response, bot.config.menus.navigation.list_button)
            for index, payload in enumerate(payloads):
                try:
                    await deliver(client, settings, (mid, index), payload)
                except httpx.HTTPError:
                    raise HTTPException(502, "WhatsApp delivery failed") from None
    return {"ok": True}
