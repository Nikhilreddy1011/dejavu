"""FastAPI app: routes and static file serving."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="DéjàVu")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
def health() -> dict:
    """Report service status and whether required API keys are configured."""
    return {
        "status": "ok",
        "hindsight_configured": bool(settings.hindsight_api_key and settings.hindsight_base_url),
        "groq_configured": bool(settings.groq_api_key),
    }


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
