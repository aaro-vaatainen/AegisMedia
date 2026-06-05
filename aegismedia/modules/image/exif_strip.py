from __future__ import annotations

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleResult, ProcessingContext


class ExifStripModule(BaseModule):
    name = "exif_strip"
    module_type = "sanitizer"
    supported_file_types = ["image/jpeg", "image/png", "image/webp"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            internal_reason="Public outputs are generated from sanitized raster data without EXIF.",
        )
