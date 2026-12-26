"""Send requests without logging message text, phone numbers or credentials."""
import asyncio
import re

import httpx

from app.config import Settings


def configured(settings: Settings) -> bool:
    return bool(
        settings.whatsapp_access_token.get_secret_value().strip()
        and settings.meta_app_secret.get_secret_value().strip()
        and re.fullmatch(r"[0-9]+", settings.whatsapp_phone_number_id)
        and re.fullmatch(r"v[0-9]+\.[0-9]+", settings.graph_api_version)
    )


async def send(client: httpx.AsyncClient, settings: Settings, payload: dict):
    url = f"{settings.graph_api_url}/{settings.whatsapp_phone_number_id}/messages"
    token = settings.whatsapp_access_token.get_secret_value()
    for attempt in range(2):
        response = await client.post(url, json=payload, headers={"Authorization": f"Bearer {token}"})
        # Retry explicit throttling once. Never blindly retry an ambiguous timeout.
        if response.status_code == 429 and attempt == 0:
            delay = response.headers.get("Retry-After", "1")
            if delay in ("0", "1", "2"):
                await asyncio.sleep(int(delay))
                continue
        response.raise_for_status()
        return
