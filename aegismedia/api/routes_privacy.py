from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse

from aegismedia.api.auth import require_api_key
from aegismedia.api.dependencies import Runtime, get_runtime
from aegismedia.api.schemas import DeleteUserDataRequest, RestoreUserDataRequest, UserDataRequest
from aegismedia.crypto.deletion_escrow import write_recovery_marker
from aegismedia.crypto.export_bundle import create_user_export_bundle
from aegismedia.privacy.manifest_generator import (
    generate_ai_policy_prompt,
    generate_privacy_manifest,
    generate_privacy_summary,
)

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get("/v1/privacy/manifest")
async def privacy_manifest(runtime: Runtime = Depends(get_runtime)) -> dict:
    return generate_privacy_manifest(runtime.config)


@router.get("/v1/privacy/summary.md", response_class=PlainTextResponse)
async def privacy_summary(runtime: Runtime = Depends(get_runtime)) -> str:
    return generate_privacy_summary(runtime.config)


@router.get("/v1/privacy/ai-policy-prompt.md", response_class=PlainTextResponse)
async def ai_policy_prompt(runtime: Runtime = Depends(get_runtime)) -> str:
    return generate_ai_policy_prompt(runtime.config)


@router.post("/v1/privacy/export-user-data")
async def export_user_data(body: UserDataRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    bundle = create_user_export_bundle(runtime.db, runtime.key_manager, body.user_id)
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "privacy.export_generated",
            "project_id": runtime.config.project.id,
            "user_id": body.user_id,
            "media_id": None,
            "actor": "system",
            "payload_json": {"bundle": str(bundle)},
        }
    )
    return {"user_id": body.user_id, "bundle_path": str(bundle)}


@router.get("/v1/privacy/export-user-data/{user_id}/download")
async def download_export(user_id: str, runtime: Runtime = Depends(get_runtime)) -> FileResponse:
    export_dir = Path("./data/exports")
    matches = sorted(export_dir.glob(f"aegismedia_export_{user_id}_*.zip"), reverse=True)
    if not matches:
        raise HTTPException(status_code=404, detail="No export bundle found.")
    return FileResponse(matches[0], media_type="application/zip", filename=matches[0].name)


@router.post("/v1/privacy/request-user-deletion")
async def request_user_deletion(body: DeleteUserDataRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    days = body.deletion_pending_days
    if days is None:
        days = runtime.config.project.crypto.deletion_pending_days
    pending_until = (datetime.now(UTC) + timedelta(days=days)).isoformat()
    runtime.db.mark_user_deletion_pending(body.user_id, pending_until)
    recovery_bundle = None
    if body.issue_recovery_bundle:
        recovery_bundle = write_recovery_marker(
            Path("./data/recovery") / f"{body.user_id}_recovery_marker.json",
            body.user_id,
            pending_until,
        )
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "media.deleted_pending",
            "project_id": runtime.config.project.id,
            "user_id": body.user_id,
            "media_id": None,
            "actor": "system",
            "payload_json": {
                "deletion_pending_until": pending_until,
                "recovery_bundle": str(recovery_bundle) if recovery_bundle else None,
            },
        }
    )
    return {
        "user_id": body.user_id,
        "status": "deletion_pending",
        "deletion_pending_until": pending_until,
        "recovery_bundle": str(recovery_bundle) if recovery_bundle else None,
    }


@router.post("/v1/privacy/restore-user-data")
async def restore_user_data(body: RestoreUserDataRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    runtime.db.restore_user_deletion_pending(body.user_id)
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "privacy.user_restored",
            "project_id": runtime.config.project.id,
            "user_id": body.user_id,
            "media_id": None,
            "actor": "system",
            "payload_json": {"recovery_bundle": body.recovery_bundle},
        }
    )
    return {"user_id": body.user_id, "status": "restored"}


@router.post("/v1/privacy/finalize-user-deletion")
async def finalize_user_deletion(body: UserDataRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    media_items = runtime.db.list_user_media(body.user_id)
    for media in media_items:
        runtime.storage.delete_ref(media["original_storage_ref"])
        for output in runtime.db.list_outputs(media["id"]):
            runtime.storage.delete_ref(output["storage_ref"])
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "media.deleted_finalized",
            "project_id": runtime.config.project.id,
            "user_id": body.user_id,
            "media_id": None,
            "actor": "system",
            "payload_json": {
                "note": "Encrypted user key is destroyed after this audit event. Remaining blobs, if any, are crypto-shredded."
            },
        }
    )
    runtime.db.finalize_user_deletion(body.user_id)
    return {"user_id": body.user_id, "status": "deleted_finalized"}
