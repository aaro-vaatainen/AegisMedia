from __future__ import annotations

import json

from aegismedia.analytics.event_model import AnalyticsEvent


class ConsoleAnalyticsAdapter:
    def write(self, event: AnalyticsEvent) -> None:
        print(json.dumps(event.model_dump(), sort_keys=True))
