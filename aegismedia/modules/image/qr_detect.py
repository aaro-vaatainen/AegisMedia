from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class QRDetectModule(BaseModule):
    name = "qr_detect"
    module_type = "detector"
    supported_file_types = ["image/jpeg", "image/png", "image/webp"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            findings=[
                ModuleFinding(
                    type="qr_detector_unavailable",
                    severity="warning",
                    message="QR detection dependency is not installed; module skipped.",
                )
            ],
            internal_reason="Install a QR library such as pyzbar or OpenCV to enable this module.",
        )
