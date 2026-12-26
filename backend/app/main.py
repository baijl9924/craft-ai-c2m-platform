"""FastAPI entrypoint for Regional Specialty Industry AI Empowerment Platform (#1724)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app import database
from app.config_loader import (
    FRONTEND_DIST_DIR,
    IP_PIPELINE_DIR,
    load_all_industries,
)
from app.routers import (
    competition,
    enterprise,
    growth,
    ip_pipeline,
    manufacturability,
    orders,
    patterns,
    workstation,
)
from app.seed import seed_initial_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    database.init_db()
    with database.SessionLocal() as db:
        seed_initial_data(db)
    yield


app = FastAPI(
    title="Craft AI Co-Creation & C2M Platform",
    description=(
        "Regional Specialty Industry AI Empowerment Phase 1: AI Creative Workstation, "
        "Licensed Cultural Pattern Library, YAML Manufacturability Assessment, "
        "C2M Order & Double-Entry Revenue Ledger, Config-Driven Enterprise Agent Layer, "
        "Global Growth Stack, and Cultural IP Content Pipeline."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health", tags=["System"])
def health_check() -> dict[str, Any]:
    industries = sorted(load_all_industries().keys())
    return {
        "status": "ok",
        "version": "1.0.0",
        "industries_loaded": industries,
    }


app.include_router(workstation.router)
app.include_router(patterns.router)
app.include_router(manufacturability.router)
app.include_router(orders.router)
app.include_router(enterprise.router)
app.include_router(growth.router)
app.include_router(ip_pipeline.router)
app.include_router(competition.router)


def _safe_file_response(base_dir: Path, rel_path: str) -> FileResponse:
    resolved_base = base_dir.resolve()
    target = (resolved_base / rel_path).resolve()
    if resolved_base not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail="Static artifact not found.")
    return FileResponse(target)


@app.get("/static/ip-output/{file_path:path}", include_in_schema=False)
def serve_ip_output(file_path: str) -> FileResponse:
    """Serve generated cultural IP short-drama reels and metadata from ip_pipeline/output."""
    return _safe_file_response(IP_PIPELINE_DIR / "output", file_path)


@app.get("/static/ip-assets/{file_path:path}", include_in_schema=False)
def serve_ip_assets(file_path: str) -> FileResponse:
    """Serve cultural IP character sheets and visual library assets from ip_pipeline/assets."""
    return _safe_file_response(IP_PIPELINE_DIR / "assets", file_path)


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend_spa(full_path: str):
    """Serve built Vite frontend static files when frontend/dist exists."""
    if full_path.startswith("api/") or full_path.startswith("static/"):
        raise HTTPException(status_code=404, detail="Endpoint not found.")

    dist_dir = FRONTEND_DIST_DIR.resolve()
    if not dist_dir.exists():
        if not full_path:
            return {
                "service": "Craft AI Co-Creation & C2M Platform API",
                "version": "1.0.0",
                "docs": "/docs",
                "health": "/api/v1/health",
            }
        raise HTTPException(status_code=404, detail="Not found.")

    if full_path:
        candidate = (dist_dir / full_path).resolve()
        if dist_dir in candidate.parents and candidate.is_file():
            return FileResponse(candidate)

    index_file = dist_dir / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    raise HTTPException(status_code=404, detail="Frontend build index.html not found.")
