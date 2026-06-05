from __future__ import annotations

from aegismedia.core.constants import MODULE_STATUS_SKIPPED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


class PDFMetadataExtractStubModule(BaseModule):
    name = "pdf_metadata_extract_stub"
    module_type = "extractor"
    supported_file_types = ["application/pdf"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_SKIPPED,
            findings=[ModuleFinding(type="pdf_metadata_extract_stub", message="PDF metadata extraction is planned.")],
        )
