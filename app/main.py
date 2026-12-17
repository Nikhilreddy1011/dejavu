"""FastAPI app: routes and static file serving."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.memory import MemoryService, MemoryServiceError
from scripts.seed import run_seed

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


@app.post("/api/memory/seed")
def seed_memory(limit: int | None = None) -> dict:
    """Replay data/acme_pay.json into Hindsight, optionally only up through the Nth incident."""
    try:
        return run_seed(limit=limit, reset=False, show_progress=False)
    except MemoryServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/memory/stats")
def memory_stats() -> dict:
    """Local seed-progress counts plus Hindsight's own memory-unit total."""
    try:
        return MemoryService().get_stats()
    except MemoryServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/memory/patterns")
def memory_patterns() -> dict:
    """Recurring failure patterns / risky-change observations Hindsight has consolidated."""
    try:
        return {"patterns": MemoryService().get_learned_patterns()}
    except MemoryServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/memory/reset")
def reset_memory() -> dict:
    """Delete and recreate the Acme Pay memory bank (for demo resets)."""
    try:
        MemoryService().reset_bank()
    except MemoryServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"status": "reset"}
