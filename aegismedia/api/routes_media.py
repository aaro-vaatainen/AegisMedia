from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from aegismedia.api.auth import require_api_key
from aegismedia.api.dependencies import Runtime, get_runtime

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get("/v1/media/{media_id}")
async def get_media(media_id: str, runtime: Runtime = Depends(get_runtime)) -> dict:
    media = runtime.db.get_media(media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media item not found.")
    return {"media": media, "outputs": runtime.db.list_outputs(media_id)}


@router.get("/v1/media/{media_id}/analysis")
async def get_media_analysis(media_id: str, runtime: Runtime = Depends(get_runtime)) -> dict:
    media = runtime.db.get_media(media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media item not found.")
    rows = []
    for row in runtime.db.list_analysis(media_id):
        item = dict(row)
        item["findings"] = runtime.key_manager.decrypt_json_for_user(
            runtime.db, media["user_id"], item.pop("findings_json")
        )
        item["extracted_fields"] = runtime.key_manager.decrypt_json_for_user(
            runtime.db, media["user_id"], item.pop("extracted_fields_json")
        )
        rows.append(item)
    return {"media_id": media_id, "analysis": rows}


@router.get("/v1/media/{media_id}/outputs/{variant_id}")
async def get_output(media_id: str, variant_id: str, runtime: Runtime = Depends(get_runtime)) -> FileResponse:
    output = runtime.db.get_output(media_id, variant_id)
    if not output:
        raise HTTPException(status_code=404, detail="Output variant not found.")
    path = runtime.storage.resolve_ref(output["storage_ref"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Output file missing from storage.")
    return FileResponse(path, media_type=output["mime_type"])
