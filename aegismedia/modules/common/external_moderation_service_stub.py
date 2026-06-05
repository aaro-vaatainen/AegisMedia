from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class ExternalModerationServiceStubModule(BaseModule):
    name = "external_moderation_service_stub"
    module_type = "classifier"

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            findings=[
                ModuleFinding(
                    type="external_moderation_service_stub",
                    message="External moderation service integration is not configured in the MVP.",
                )
            ],
        )
