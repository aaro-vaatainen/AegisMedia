from __future__ import annotations

from PIL import Image

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleResult, ProcessingContext
from aegismedia.modules.image._utils import MIME_BY_FORMAT


class MetadataExtractModule(BaseModule):
    name = "metadata_extract"
    module_type = "extractor"
    supported_file_types = ["image/jpeg", "image/png", "image/webp"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        extracted = {}
        with Image.open(context.input_file_path) as image:
            fields = {
                "mime_type": MIME_BY_FORMAT.get(image.format or "", "application/octet-stream"),
                "width": image.width,
                "height": image.height,
                "image_mode": image.mode,
            }
        for name, value in fields.items():
            if context.collect_field(name, value, self.name):
                extracted[name] = value
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            extracted_fields=extracted,
            privacy_fields_collected=list(extracted),
        )
