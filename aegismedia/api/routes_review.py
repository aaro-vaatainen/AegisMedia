from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException

from aegismedia.api.auth import require_api_key
from aegismedia.api.dependencies import Runtime, get_runtime
from aegismedia.api.schemas import ReviewDecisionRequest
from aegismedia.core.constants import (
    MEDIA_STATUS_APPROVED,
    MEDIA_STATUS_REJECTED,
    REVIEW_APPROVED_BY_ADMIN,
    REVIEW_REJECTED_BY_ADMIN,
)

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get("/v1/review/queue")
async def review_queue(runtime: Runtime = Depends(get_runtime)) -> dict:
    items = []
    for item in runtime.db.list_review_queue():
        outputs = runtime.db.list_outputs(item["media_id"])
        item = dict(item)
        item["outputs"] = outputs
        items.append(item)
    return {"items": items}


@router.post("/v1/review/{media_id}/approve")
async def approve(media_id: str, body: ReviewDecisionRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    media = runtime.db.get_media(media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media item not found.")
    runtime.db.decide_review(media_id, REVIEW_APPROVED_BY_ADMIN, "approve", body.admin_note)
    runtime.db.update_media_status(media_id, MEDIA_STATUS_APPROVED, REVIEW_APPROVED_BY_ADMIN, media["risk_score"])
    runtime.db.set_outputs_public(media_id, True)
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "review.approved",
            "project_id": runtime.config.project.id,
            "user_id": media["user_id"],
            "media_id": media_id,
            "actor": "admin",
            "payload_json": {"admin_note": body.admin_note},
        }
    )
    return {"media_id": media_id, "status": MEDIA_STATUS_APPROVED}


@router.post("/v1/review/{media_id}/reject")
async def reject(media_id: str, body: ReviewDecisionRequest, runtime: Runtime = Depends(get_runtime)) -> dict:
    media = runtime.db.get_media(media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media item not found.")
    runtime.db.decide_review(media_id, REVIEW_REJECTED_BY_ADMIN, "reject", body.admin_note)
    runtime.db.update_media_status(media_id, MEDIA_STATUS_REJECTED, REVIEW_REJECTED_BY_ADMIN, media["risk_score"])
    runtime.db.set_outputs_public(media_id, False)
    runtime.db.add_audit_event(
        {
            "id": uuid.uuid4().hex,
            "event_type": "review.rejected",
            "project_id": runtime.config.project.id,
            "user_id": media["user_id"],
            "media_id": media_id,
            "actor": "admin",
            "payload_json": {"admin_note": body.admin_note},
        }
    )
    return {"media_id": media_id, "status": MEDIA_STATUS_REJECTED}
