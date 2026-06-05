from __future__ import annotations

import uuid

from aegismedia.analytics.event_model import AnalyticsEvent


class DatabaseAnalyticsAdapter:
    def __init__(self, db: object) -> None:
        self.db = db

    def write(self, event: AnalyticsEvent) -> None:
        self.db.add_audit_event(
            {
                "id": uuid.uuid4().hex,
                "event_type": event.event_type,
                "project_id": event.project_id,
                "user_id": event.user_id,
                "media_id": event.media_id,
                "actor": "analytics",
                "payload_json": event.model_dump(),
            }
        )
