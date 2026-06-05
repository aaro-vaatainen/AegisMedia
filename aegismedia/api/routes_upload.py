from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from aegismedia.api.auth import require_api_key
from aegismedia.api.dependencies import Runtime, get_runtime
from aegismedia.core.errors import ProcessingError
from aegismedia.storage.pathing import safe_filename

router = APIRouter(dependencies=[Depends(require_api_key)])


def _json_form(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        decoded = json.loads(value)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON form field: {exc}") from exc
    if not isinstance(decoded, dict):
        raise HTTPException(status_code=400, detail="JSON form field must be an object.")
    return decoded


@router.post("/v1/media/upload")
async def upload_media(
    file: UploadFile = File(...),
    flow_id: str = Form(...),
    user_id: str = Form(...),
    project_id: str | None = Form(default=None),
    tenant_id: str | None = Form(default=None),
    username: str | None = Form(default=None),
    claimed_country: str | None = Form(default=None),
    claimed_region: str | None = Form(default=None),
    consent_flags: str | None = Form(default="{}"),
    upstream_context: str | None = Form(default="{}"),
    runtime: Runtime = Depends(get_runtime),
) -> dict[str, Any]:
    if project_id and project_id != runtime.config.project.id:
        raise HTTPException(status_code=400, detail="project_id does not match this AegisMedia instance.")
    if flow_id not in runtime.config.flows:
        raise HTTPException(status_code=400, detail="Unknown flow_id.")

    suffix = Path(file.filename or "upload.bin").suffix
    safe_name = safe_filename(file.filename or "upload.bin")
    max_bytes = runtime.config.flows[flow_id].max_file_size_mb * 1024 * 1024
    bytes_written = 0
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, dir=runtime.upload_tmp_path) as handle:
        tmp_path = Path(handle.name)
        while chunk := await file.read(1024 * 1024):
            bytes_written += len(chunk)
            if bytes_written > max_bytes:
                tmp_path.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File exceeds configured flow limit.")
            handle.write(chunk)

    try:
        return runtime.engine.process_file(
            tmp_path,
            original_filename=safe_name,
            flow_id=flow_id,
            user_id=user_id,
            tenant_id=tenant_id,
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
