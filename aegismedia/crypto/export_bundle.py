from __future__ import annotations

import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def create_user_export_bundle(
    db: object,
    key_manager: object,
    user_id: str,
    output_dir: str | Path = "./data/exports",
) -> Path:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    bundle_path = output_path / f"aegismedia_export_{user_id}_{timestamp}.zip"

    media_items = db.list_user_media(user_id)
    audit_events = db.list_audit_events_for_user(user_id)
    analysis: dict[str, list[dict[str, Any]]] = {}
    outputs: dict[str, list[dict[str, Any]]] = {}
    for media in media_items:
        media_id = media["id"]
        outputs[media_id] = db.list_outputs(media_id)
        decrypted_rows: list[dict[str, Any]] = []
        for row in db.list_analysis(media_id):
            copy = dict(row)
            copy["findings"] = key_manager.decrypt_json_for_user(db, user_id, copy.pop("findings_json"))
            copy["extracted_fields"] = key_manager.decrypt_json_for_user(
                db, user_id, copy.pop("extracted_fields_json")
            )
            decrypted_rows.append(copy)
        analysis[media_id] = decrypted_rows

    payload = {
        "exported_at": datetime.now(UTC).isoformat(),
        "user_id": user_id,
        "media_items": media_items,
        "outputs": outputs,
        "analysis": analysis,
        "audit_events": audit_events,
    }

    with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("export.json", json.dumps(payload, indent=2, sort_keys=True, default=str))
    return bundle_path
