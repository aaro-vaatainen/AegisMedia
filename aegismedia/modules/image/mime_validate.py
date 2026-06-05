from __future__ import annotations

from PIL import Image

from aegismedia.core.constants import MODULE_STATUS_FAILED, MODULE_STATUS_PASSED
from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext
from aegismedia.modules.image._utils import sniff_mime


class MimeValidateModule(BaseModule):
    name = "mime_validate"
    module_type = "validator"
    supported_file_types = ["image/jpeg", "image/png", "image/webp", "image/heic"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        detected_mime = sniff_mime(context.input_file_path)
        extracted: dict[str, str] = {}
        if context.collect_field("mime_type", detected_mime, self.name):
            extracted["mime_type"] = detected_mime

        if detected_mime not in context.flow_config.allowed_mime_types:
            return ModuleResult(
                module_name=self.name,
                version=self.version,
                status=MODULE_STATUS_FAILED,
                findings=[
                    ModuleFinding(
                        type="mime_not_allowed",
                        severity="error",
                        public=True,
                        message="File type is not allowed for this flow.",
                        data={"detected_mime": detected_mime},
                    )
                ],
                extracted_fields=extracted,
                public_reason="File type is not allowed.",
            )

        if detected_mime == "image/heic":
            return ModuleResult(
                module_name=self.name,
                version=self.version,
                status=MODULE_STATUS_FAILED,
                findings=[
                    ModuleFinding(
                        type="heic_dependency_missing",
                        severity="warning",
                        public=True,
                        message="HEIC is allowed by config but not enabled in this MVP environment.",
                    )
                ],
                extracted_fields=extracted,
                public_reason="HEIC support is not enabled yet.",
            )

        try:
            with Image.open(context.input_file_path) as image:
                image.verify()
        except Exception as exc:
            return ModuleResult(
                module_name=self.name,
                version=self.version,
                status=MODULE_STATUS_FAILED,
                findings=[
                    ModuleFinding(
                        type="image_decode_failed",
                        severity="error",
                        public=True,
                        message="Image could not be decoded safely.",
                        data={"error": str(exc)},
                    )
                ],
                extracted_fields=extracted,
                public_reason="Image could not be decoded.",
            )

        return ModuleResult(
            module_name=self.name,
            version=self.version,
            status=MODULE_STATUS_PASSED,
            extracted_fields=extracted,
            privacy_fields_collected=list(extracted),
        )
