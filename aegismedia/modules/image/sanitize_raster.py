from __future__ import annotations

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleResult, ProcessingContext
from aegismedia.modules.image._utils import open_oriented_rgb


class SanitizeRasterModule(BaseModule):
    name = "sanitize_raster"
    module_type = "sanitizer"
    supported_file_types = ["image/jpeg", "image/png", "image/webp"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        sanitized_path = context.working_dir / "sanitized.png"
        image = open_oriented_rgb(context.current_file_path or context.input_file_path)
        image.save(sanitized_path, format="PNG")
        context.current_file_path = sanitized_path
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            artifacts_created=[str(sanitized_path)],
            internal_reason="Raster was decoded and re-encoded without original metadata.",
        )
