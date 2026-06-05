from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class AIImageDetectorStubModule(BaseModule):
    name = "ai_image_detector_stub"
    module_type = "classifier"

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            findings=[ModuleFinding(type="ai_image_detector_stub", message="AI image detection is not enabled.")],
        )
