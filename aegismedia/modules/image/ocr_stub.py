from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class OCRStubModule(BaseModule):
    name = "ocr_stub"
    module_type = "detector"

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            findings=[ModuleFinding(type="ocr_not_configured", message="OCR is a stub in the MVP.")],
        )
