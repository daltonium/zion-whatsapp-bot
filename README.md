# Zion Seminary WhatsApp bot

A FastAPI webhook turns the static content in data/ into WhatsApp reply buttons and lists. The simulator runs without a Meta account. All course and prayer data is illustrative until approved by the Seminary.

## Local development (PowerShell, Python 3.12)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -m pytest -q
python simulator.py --debug
```

Try 1, 2, 3 for Course Details → 10th Completed → Diploma. Type Hi to reset or q to quit. Numbers simulate taps locally. In WhatsApp, tap a button or list item. Omit --debug to hide API payloads.

Run locally with `python -m uvicorn main:app --no-access-log`. GET /health reports application readiness, not Meta connectivity. Keep verification tokens and webhook query strings out of logs.

## Test deployment

1. Import this repository in Vercel with the repository root as the project directory and FastAPI as the framework. Check plan eligibility for institutional use before launch.
2. Set the variables from .env.example in the deployment dashboard. Never commit .env. Use APP_ENV=testing, DEBUG=false, the test sender's phone number ID, Meta app secret, access token and Graph version (including the v). Generate a separate random webhook verify token. Set WHATSAPP_TEST_RECIPIENT to your verified personal test number with country code and digits only. Outside production all other senders are ignored.
3. Deploy and check /health. Configure the public HTTPS /webhook URL and the same verify token in Meta. Subscribe to messages on the matching WhatsApp business account. No Flow ID is needed.
4. Send Hi from the test phone. Check Course Details, Back, prayer information and the unavailable document response. A successful API request indicates acceptance, not confirmed delivery.

## Before launch

- Confirm the official course eligibility, dates, contact details and prayer schedule. Replace demo content before setting demo_data to false in courses, prayer and contact. Use public HTTPS links for PDFs. Redeploy after JSON changes.
- Configure the authorized production sender and credentials. APP_ENV=production removes the test-recipient restriction. DEBUG must be false.
- Phase 3 uses positional menu IDs. Reordering or removing options can change what old taps mean. Version IDs before changing live menus.
- Current duplicate suppression is bounded and local to a warm instance for five minutes. Add shared durable tracking for cross-instance retries before public launch. Sends are synchronous. For high traffic use a durable queue and acknowledge after enqueueing.
- No prayer requests are collected by the bot. The prayer menu displays contact instructions.
