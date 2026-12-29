"""FastAPI application entrypoint serving both API and compiled React SPA from one origin."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
import shutil

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.data_gen import seed_database
from app.db import SessionLocal, engine
from app.routes import router

BACKEND_DIR = Path(__file__).resolve().parent.parent
STATIC_CANDIDATES = [
    BACKEND_DIR / "static",
    BACKEND_DIR.parent / "frontend" / "dist",
]


def _resolve_static_dir() -> Path | None:
    for p in STATIC_CANDIDATES:
        if (p / "index.html").exists():
            return p
    return None


def _ensure_baseline_snapshot() -> None:
    db_file = Path(settings.database_path)
    if not db_file.is_absolute():
        db_file = (BACKEND_DIR / db_file).resolve()
    snap_file = db_file.with_name(f"baseline_seed_{settings.dataset_seed}.db")
    if db_file.exists() and not snap_file.exists():
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("PRAGMA wal_checkpoint(TRUNCATE)"))
            conn.commit()
        engine.dispose()
        shutil.copy2(db_file, snap_file)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.auto_seed_on_startup:
        db = SessionLocal()
        try:
            seed_database(db, force=False)
        finally:
            db.close()
        _ensure_baseline_snapshot()
    yield


app = FastAPI(
    title="Revenue Intelligence Platform",
    description="Independent synthetic enterprise revenue operations, commercial sales ops, deal ops, and GTM intelligence prototype.",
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

app.include_router(router)

static_dir = _resolve_static_dir()
if static_dir:
    assets_dir = static_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            return {"detail": "Not Found"}
        candidate = static_dir / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(static_dir / "index.html"))
