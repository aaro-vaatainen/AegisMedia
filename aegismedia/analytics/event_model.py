from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class AnalyticsEvent(BaseModel):
    event_id: str
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    project_id: str
    flow_id: str | None = None
    user_id: str | None = None
    media_id: str | None = None
    event_type: str
    encrypted_payload: str | None = None
    plain_operational_fields: dict[str, Any] = Field(default_factory=dict)
    module_name: str | None = None
    risk_score: int | None = None
    retention_class: str = "operational"
