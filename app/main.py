"""FastAPI web app for pali-stats dashboard."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.database import (
    init_db,
    get_usage_daily,
    get_usage_file_history,
    get_usage_top_files,
    get_traffic_daily,
)

app = FastAPI(title="pali-stats")

HERE = Path(__file__).resolve().parent

# Mount static files
app.mount("/static", StaticFiles(directory=str(HERE / "static")), name="static")

# Jinja2 template
from jinja2 import Environment, FileSystemLoader

templates = Environment(loader=FileSystemLoader(str(HERE / "templates")))


@app.on_event("startup")
async def startup() -> None:
    await init_db()


# ── API ──────────────────────────────────────────────────────────────────────


@app.get("/api/usage/daily")
async def api_usage_daily():
    return await get_usage_daily()


@app.get("/api/usage/files")
async def api_usage_files(path: str = ""):
    if path:
        return await get_usage_file_history(path)
    return await get_usage_top_files()


@app.get("/api/traffic/daily")
async def api_traffic_daily():
    return await get_traffic_daily()


# ── Page ─────────────────────────────────────────────────────────────────────


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    tmpl = templates.get_template("index.html")
    return tmpl.render()
