"""FastAPI backend for Basic Movie Recommendation System."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from src.item_cf import ItemCFRecommender

PROJECT_ROOT = Path(__file__).resolve().parent
PROC_DIR = PROJECT_ROOT / "data" / "processed"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
STATIC_DIR = PROJECT_ROOT / "static"

app = FastAPI(title="Basic Movie Recommendation System", version="1.0.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_CF: ItemCFRecommender | None = None


def get_cf() -> ItemCFRecommender:
    global _CF
    if _CF is None:
        if not (PROC_DIR / "movies.json").exists():
            raise HTTPException(status_code=503, detail="CF matrix not built yet.")
        _CF = ItemCFRecommender(PROC_DIR)
    return _CF


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((TEMPLATES_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/metrics")
def metrics() -> Any:
    return json.loads((PROC_DIR / "metrics.json").read_text(encoding="utf-8"))


@app.get("/api/movies")
def movies(search: str = Query(""), limit: int = Query(120)) -> list[dict[str, Any]]:
    q = search.strip().lower()
    items = get_cf().movies
    if q:
        items = [m for m in items if q in m["title"].lower()]
    return items[:limit]


@app.get("/api/similar/{idx}")
def similar(idx: int, top_k: int = Query(8, ge=1, le=20)) -> dict[str, Any]:
    return get_cf().similar(idx, top_k=top_k)
