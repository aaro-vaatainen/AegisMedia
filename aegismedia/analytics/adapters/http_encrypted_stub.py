from __future__ import annotations

from aegismedia.analytics.event_model import AnalyticsEvent


class HTTPEncryptedAnalyticsStubAdapter:
    def write(self, event: AnalyticsEvent) -> None:
        raise NotImplementedError("Encrypted HTTP analytics export is a future adapter stub.")
