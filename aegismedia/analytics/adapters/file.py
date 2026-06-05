from __future__ import annotations

import json
from pathlib import Path

from aegismedia.analytics.event_model import AnalyticsEvent


class FileAnalyticsAdapter:
    def __init__(self, path: str | Path = "./data/analytics/events.jsonl") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: AnalyticsEvent) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.model_dump(), sort_keys=True) + "\n")
