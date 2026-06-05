from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class MetadataWatermarkModule(BaseModule):
    name = "metadata_watermark"
    module_type = "watermark"

    def run(self, context: ProcessingContext) -> ModuleResult:
        enabled = context.flow_config.watermark.metadata.enabled
        status = MODULE_STATUS_SKIPPED if not enabled else MODULE_STATUS_SKIPPED
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=status,
            findings=[
                ModuleFinding(
                    type="metadata_watermark_limited",
                    severity="info",
                    message="Metadata watermarking is optional and unreliable after third-party re-encoding.",
                    data={"enabled": enabled},
                )
            ],
        )
