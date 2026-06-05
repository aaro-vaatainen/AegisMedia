from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from aegismedia.api.routes_health import router as health_router
from aegismedia.api.routes_media import router as media_router
from aegismedia.api.routes_privacy import router as privacy_router
from aegismedia.api.routes_review import router as review_router
from aegismedia.api.routes_upload import router as upload_router
from aegismedia.demo.app import router as demo_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="AegisMedia",
        version="0.1.0",
        description="Internal privacy-aware media sanitization and analysis service.",
    )
    static_path = Path(__file__).resolve().parents[1] / "demo" / "static"
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")
    app.include_router(health_router)
    app.include_router(upload_router)
    app.include_router(media_router)
    app.include_router(review_router)
    app.include_router(privacy_router)
    app.include_router(demo_router)
    return app


app = create_app()
