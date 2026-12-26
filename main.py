import os
from html import escape

from fastapi.responses import HTMLResponse
from fastapi import FastAPI

from app.config import get_bot_config, get_settings
from app.webhook import router

get_bot_config()  # Validate all menu references before serving traffic.
app = FastAPI(title=get_settings().app_name, docs_url=None, redoc_url=None)
app.include_router(router)


@app.get("/")
def index():
    return {"name": app.title}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/data-deletion", response_class=HTMLResponse)
def data_deletion():
    email = os.getenv("PRIVACY_CONTACT_EMAIL", "").strip()
    contact = ("Email <strong>" + escape(email) + "</strong>"
               if email else "Contact the Zion Seminary office directly")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Data deletion | Zion Seminary WhatsApp Bot</title>
<style>
body {{max-width:42rem;margin:5vh auto;padding:1.5rem;color:#202738;
font:1.08rem/1.6 system-ui,sans-serif;overflow-wrap:anywhere}}
h1,h2 {{line-height:1.2;color:#283f65}} h2 {{font-size:1.25rem;margin-top:2rem}}
</style></head><body><main>
<strong>Zion Seminary WhatsApp Bot</strong>
<h1>How to request data deletion</h1>
<p>{contact} and ask for “WhatsApp bot data deletion”. The automated menu
cannot process deletion requests.</p>
<p>Include the WhatsApp number you used with its country code and the approximate
date of your interaction. Please leave out passwords, verification codes and
personal prayer details.</p>
<h2>What the bot processes</h2>
<p>The bot uses your sender number and incoming message or menu selection
to send a reply. It has no chat history database. It temporarily keeps message
IDs in server memory to avoid duplicate replies. Hosting and messaging services
may keep separate operational records.</p>
<h2>Removing your copy</h2>
<p>To remove the conversation from your device, open WhatsApp, select the
Zion Seminary conversation and choose Delete chat. This only affects your
copy and does not send a deletion request to the Seminary.</p>
</main></body></html>"""
