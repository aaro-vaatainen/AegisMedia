from __future__ import annotations

from fastapi import APIRouter, Depends

from aegismedia.api.dependencies import Runtime, get_runtime

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready(runtime: Runtime = Depends(get_runtime)) -> dict[str, str]:
    return {"status": "ready", "project_id": runtime.config.project.id}
