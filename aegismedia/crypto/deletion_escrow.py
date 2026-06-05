from __future__ import annotations

import json
from pathlib import Path


def write_recovery_marker(path: str | Path, user_id: str, pending_until: str) -> Path:
    """Write a demo recovery marker.

    This is intentionally not a production key escrow format. The MVP marks the
    workflow boundary without pretending to solve user-held recovery yet.
    """

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "user_id": user_id,
                "deletion_pending_until": pending_until,
                "warning": "Demo marker only. Production recovery needs user-held encryption.",
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    return output
