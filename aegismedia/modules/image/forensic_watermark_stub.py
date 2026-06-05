from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class ForensicWatermarkStubModule(BaseModule):
    name = "forensic_watermark_stub"
    module_type = "watermark"

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            findings=[
                ModuleFinding(
                    type="forensic_watermark_stub",
                    message="Forensic watermarking interface exists but no tamper-proof claim is made.",
                )
            ],
        )
