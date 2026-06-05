from __future__ import annotations

from aegismedia.analytics.event_model import AnalyticsEvent


class AnalyticsWriter:
    def __init__(self, adapters: list[object] | None = None) -> None:
        self.adapters = adapters or []

    def write(self, event: AnalyticsEvent) -> None:
        for adapter in self.adapters:
            adapter.write(event)
