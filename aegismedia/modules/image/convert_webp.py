from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleResult, ProcessingContext


class ConvertWebPModule(BaseModule):
    name = "convert_webp"
    module_type = "transformer"

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            internal_reason="Output variants are encoded as WebP by the flow output generator.",
        )
