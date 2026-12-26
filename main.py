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


def contact_instruction():
    email = os.getenv("PRIVACY_CONTACT_EMAIL", "").strip()
    contact = ("Email <strong>" + escape(email) + "</strong>"
               if email else "Contact the Zion Seminary office directly")
    return contact


def policy_page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Zion Seminary WhatsApp Bot</title>
<style>
body {{max-width:42rem;margin:5vh auto;padding:1.5rem;color:#202738;
font:1.08rem/1.6 system-ui,sans-serif;overflow-wrap:anywhere}}
h1,h2 {{line-height:1.2;color:#283f65}} h2 {{font-size:1.25rem;margin-top:2rem}}
</style></head><body><main>
<strong>Zion Seminary WhatsApp Bot</strong>
<h1>{title}</h1>
{body}
<hr><nav><a href="/privacy">Privacy Policy</a> · <a href="/terms">Terms of Service</a>
· <a href="/data-deletion">Data deletion</a></nav>
</main></body></html>"""


@app.get("/data-deletion", response_class=HTMLResponse)
def data_deletion():
    contact = contact_instruction()
    return policy_page("How to request data deletion", f"""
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
copy and does not send a deletion request to the Seminary.</p>""")


@app.get("/privacy", response_class=HTMLResponse)
def privacy():
    return policy_page("Privacy Policy", f"""
<p>This policy covers the Zion Seminary WhatsApp Bot. You can browse course,
admission and prayer information by selecting menu options.</p>
<h2>Information used to reply</h2>
<p>WhatsApp sends the bot your WhatsApp number, message content or selection,
message ID and related delivery details. We use the number to address replies
and the message or selection to choose the next menu. A qualification selection
determines which courses appear.</p>
<h2>Processing and storage</h2>
<p>Meta delivers messages through WhatsApp, and Vercel hosts the bot.
The bot does not maintain a database of conversations or student profiles.
It keeps recent message IDs in server memory to suppress duplicate replies
for five minutes. IDs may remain in memory until eviction or restart.</p>
<p>Messaging and hosting providers may retain separate operational records.
See the <a href="https://www.whatsapp.com/legal/privacy-policy">WhatsApp privacy policy</a>
and <a href="https://vercel.com/legal/privacy-policy">Vercel privacy policy</a>.</p>
<h2>Your choices</h2>
<p>You can stop messaging at any time. Please avoid sending personal prayer
details, identity documents or passwords. The bot displays information
about prayer services and does not forward requests to a prayer team.</p>
<p>{contact_instruction()} with privacy questions or follow the
<a href="/data-deletion">data deletion instructions</a>.</p>""")


@app.get("/terms", response_class=HTMLResponse)
def terms():
    return policy_page("Terms of Service", f"""
<p>The Zion Seminary WhatsApp Bot provides automated information about courses,
admissions, prayer services and office contacts. Send Hi to open the menu.</p>
<h2>Using the information</h2>
<p>During testing, course details, eligibility rules and schedules may be
examples. Confirm details with the Seminary before applying or making plans.
Selecting a course does not submit an application, reserve a place or confirm
admission.</p>
<h2>Using the service</h2>
<p>Use the menu for genuine enquiries. Do not send spam, attempt to disrupt
the service or submit someone else’s private information. The bot does not
accept payments or provide emergency support.</p>
<h2>Availability and questions</h2>
<p>Menu content can change and replies may be delayed or unavailable.
{contact_instruction()} if you need assistance. Read our
<a href="/privacy">Privacy Policy</a> for details about message handling.</p>""")
