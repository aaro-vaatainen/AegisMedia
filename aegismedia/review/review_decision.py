from __future__ import annotations

from aegismedia.core.constants import MEDIA_STATUS_APPROVED, MEDIA_STATUS_REJECTED


def status_for_admin_decision(decision: str) -> str:
    if decision == "approve":
        return MEDIA_STATUS_APPROVED
    return MEDIA_STATUS_REJECTED
