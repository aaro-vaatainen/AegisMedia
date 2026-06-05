from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class NSFWClassifierStubModule(BaseModule):
    name = "nsfw_classifier_stub"
    module_type = "classifier"

    def run(self, context: ProcessingContext) -> ModuleResult:
        policy = context.flow_config.moderation.nsfw
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            findings=[
                ModuleFinding(
                    type="nsfw_classifier_stub",
                    severity="info",
                    message="No NSFW model is configured; flow policy is preserved for future classifier.",
                    data={"policy": policy},
                )
            ],
            extracted_fields={"nsfw_stub_score": 0},
        )
