from __future__ import annotations

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleResult, ProcessingContext
from aegismedia.modules.image._utils import sha256_file


class DuplicateHashModule(BaseModule):
    name = "duplicate_hash"
    module_type = "detector"
    supported_file_types = ["image/jpeg", "image/png", "image/webp"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        digest = sha256_file(context.input_file_path)
        extracted = {}
        if context.collect_field("duplicate_hash", digest, self.name):
            extracted["duplicate_hash"] = digest
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            extracted_fields=extracted,
            privacy_fields_collected=list(extracted),
        )
