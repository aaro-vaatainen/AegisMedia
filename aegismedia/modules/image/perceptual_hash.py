from __future__ import annotations

from PIL import Image

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleResult, ProcessingContext


class PerceptualHashModule(BaseModule):
    name = "perceptual_hash"
    module_type = "detector"
    supported_file_types = ["image/jpeg", "image/png", "image/webp"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        with Image.open(context.input_file_path) as image:
            small = image.convert("L").resize((8, 8))
            pixels = list(small.tobytes())
        average = sum(pixels) / len(pixels)
        bits = "".join("1" if pixel >= average else "0" for pixel in pixels)
        hash_value = f"{int(bits, 2):016x}"
        extracted = {}
        if context.collect_field("perceptual_hash", hash_value, self.name):
            extracted["perceptual_hash"] = hash_value
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            extracted_fields=extracted,
            privacy_fields_collected=list(extracted),
        )
