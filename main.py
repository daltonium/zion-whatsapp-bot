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
