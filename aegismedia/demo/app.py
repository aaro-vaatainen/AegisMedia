from __future__ import annotations

import json
import tempfile
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from aegismedia.api.dependencies import Runtime, get_runtime
from aegismedia.core.constants import (
    MEDIA_STATUS_APPROVED,
    MEDIA_STATUS_REJECTED,
    REVIEW_APPROVED_BY_ADMIN,
    REVIEW_REJECTED_BY_ADMIN,
)
from aegismedia.core.errors import ProcessingError
from aegismedia.privacy.manifest_generator import generate_privacy_manifest, generate_privacy_summary
from aegismedia.storage.pathing import safe_filename

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
router = APIRouter()


def _json_form(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=400, detail="JSON must be an object.")
    return parsed


@router.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse("/demo")


@router.get("/demo", response_class=HTMLResponse)
async def demo_index(request: Request, runtime: Runtime = Depends(get_runtime)) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "flows": runtime.config.flows,
            "project": runtime.config.project,
        },
    )


@router.post("/demo/upload", response_class=HTMLResponse)
async def demo_upload(
    request: Request,
    file: UploadFile = File(...),
    flow_id: str = Form(...),
    user_id: str = Form(...),
    username: str | None = Form(default=None),
    claimed_country: str | None = Form(default=None),
    claimed_region: str | None = Form(default=None),
    consent_flags: str | None = Form(default="{}"),
    upstream_context: str | None = Form(default="{}"),
    runtime: Runtime = Depends(get_runtime),
) -> HTMLResponse:
    suffix = Path(file.filename or "upload.bin").suffix
    safe_name = safe_filename(file.filename or "upload.bin")
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, dir=runtime.upload_tmp_path) as handle:
        tmp_path = Path(handle.name)
        while chunk := await file.read(1024 * 1024):
            handle.write(chunk)
    try:
        result = runtime.engine.process_file(
            tmp_path,
            original_filename=safe_name,
            flow_id=flow_id,
            user_id=user_id,
            username=username,
            claimed_country=claimed_country,
            claimed_region=claimed_region,
            consent_flags=_json_form(consent_flags),
            upstream_context=_json_form(upstream_context),
        )
    except ProcessingError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        tmp_path.unlink(missing_ok=True)
    return templates.TemplateResponse(
        request,
        "result.html",
        {
            "result": result,
            "raw_json": json.dumps(result, indent=2, sort_keys=True),
        },
    )


@router.get("/demo/privacy", response_class=HTMLResponse)
async def demo_privacy(request: Request, runtime: Runtime = Depends(get_runtime)) -> HTMLResponse:
    manifest = generate_privacy_manifest(runtime.config)
    return templates.TemplateResponse(
        request,
        "privacy.html",
        {
            "summary": generate_privacy_summary(runtime.config),
            "manifest_json": json.dumps(manifest, indent=2, sort_keys=True),
        },
    )


@router.get("/demo/review", response_class=HTMLResponse)
async def demo_review(request: Request, runtime: Runtime = Depends(get_runtime)) -> HTMLResponse:
    items = []
    for item in runtime.db.list_review_queue():
        item = dict(item)
        item["outputs"] = runtime.db.list_outputs(item["media_id"])
        items.append(item)
    return templates.TemplateResponse(request, "review.html", {"items": items})


@router.post("/demo/review/{media_id}/approve")
async def demo_approve(media_id: str, runtime: Runtime = Depends(get_runtime)) -> RedirectResponse:
    media = runtime.db.get_media(media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media item not found.")
    runtime.db.decide_review(media_id, REVIEW_APPROVED_BY_ADMIN, "approve", "Demo approval")
    runtime.db.update_media_status(media_id, MEDIA_STATUS_APPROVED, REVIEW_APPROVED_BY_ADMIN, media["risk_score"])
    runtime.db.set_outputs_public(media_id, True)
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "review.approved",
            "project_id": runtime.config.project.id,
            "user_id": media["user_id"],
            "media_id": media_id,
            "actor": "demo_admin",
            "payload_json": {"admin_note": "Demo approval"},
        }
    )
    return RedirectResponse("/demo/review", status_code=303)


@router.post("/demo/review/{media_id}/reject")
async def demo_reject(media_id: str, runtime: Runtime = Depends(get_runtime)) -> RedirectResponse:
    media = runtime.db.get_media(media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media item not found.")
    runtime.db.decide_review(media_id, REVIEW_REJECTED_BY_ADMIN, "reject", "Demo rejection")
    runtime.db.update_media_status(media_id, MEDIA_STATUS_REJECTED, REVIEW_REJECTED_BY_ADMIN, media["risk_score"])
    runtime.db.set_outputs_public(media_id, False)
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "review.rejected",
            "project_id": runtime.config.project.id,
            "user_id": media["user_id"],
            "media_id": media_id,
            "actor": "demo_admin",
            "payload_json": {"admin_note": "Demo rejection"},
        }
    )
    return RedirectResponse("/demo/review", status_code=303)


@router.get("/demo/media/{media_id}/outputs/{variant_id}")
async def demo_output(media_id: str, variant_id: str, runtime: Runtime = Depends(get_runtime)) -> FileResponse:
    output = runtime.db.get_output(media_id, variant_id)
    if not output:
        raise HTTPException(status_code=404, detail="Output variant not found.")
    path = runtime.storage.resolve_ref(output["storage_ref"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Output file missing from storage.")
    return FileResponse(path, media_type=output["mime_type"])
