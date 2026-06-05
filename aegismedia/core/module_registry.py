from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from aegismedia.core.result_types import ModuleResult, ProcessingContext


class AegisModule(Protocol):
    name: str
    version: str
    supported_file_types: list[str]
    module_type: str

    def run(self, context: ProcessingContext) -> ModuleResult:
        ...


class BaseModule:
    name = "base"
    version = "0.1.0"
    supported_file_types = ["*/*"]
    module_type = "detector"

    def run(self, context: ProcessingContext) -> ModuleResult:
        return ModuleResult(module_name=self.name, version=self.version)


@dataclass
class ModuleRegistry:
    _modules: dict[str, type[AegisModule]] = field(default_factory=dict)

    def register(self, module_class: type[AegisModule]) -> None:
        self._modules[module_class.name] = module_class

    def create(self, name: str) -> AegisModule:
        if name not in self._modules:
            raise KeyError(f"Unknown AegisMedia module: {name}")
        return self._modules[name]()

    def names(self) -> list[str]:
        return sorted(self._modules)


def build_default_registry() -> ModuleRegistry:
    from aegismedia.modules.common.external_moderation_service_stub import ExternalModerationServiceStubModule
    from aegismedia.modules.common.regex_detector import RegexDetectorModule
    from aegismedia.modules.common.risk_scoring import RiskScoringModule
    from aegismedia.modules.image.ai_image_detector_stub import AIImageDetectorStubModule
    from aegismedia.modules.image.convert_webp import ConvertWebPModule
    from aegismedia.modules.image.crop import CropModule
    from aegismedia.modules.image.duplicate_hash import DuplicateHashModule
    from aegismedia.modules.image.exif_extract import ExifExtractModule
    from aegismedia.modules.image.exif_strip import ExifStripModule
    from aegismedia.modules.image.forensic_watermark_stub import ForensicWatermarkStubModule
    from aegismedia.modules.image.letterbox import LetterboxModule
    from aegismedia.modules.image.metadata_extract import MetadataExtractModule
    from aegismedia.modules.image.metadata_watermark import MetadataWatermarkModule
    from aegismedia.modules.image.mime_validate import MimeValidateModule
    from aegismedia.modules.image.nsfw_classifier_stub import NSFWClassifierStubModule
    from aegismedia.modules.image.ocr_stub import OCRStubModule
    from aegismedia.modules.image.perceptual_hash import PerceptualHashModule
    from aegismedia.modules.image.qr_detect import QRDetectModule
    from aegismedia.modules.image.resize import ResizeModule
    from aegismedia.modules.image.sanitize_raster import SanitizeRasterModule
    from aegismedia.modules.image.visible_watermark import VisibleWatermarkModule
    from aegismedia.modules.pdf.pdf_metadata_extract_stub import PDFMetadataExtractStubModule
    from aegismedia.modules.pdf.pdf_sanitize_stub import PDFSanitizeStubModule

    registry = ModuleRegistry()
    for module in [
        MimeValidateModule,
        MetadataExtractModule,
        ExifExtractModule,
        ExifStripModule,
        SanitizeRasterModule,
        ResizeModule,
        CropModule,
        LetterboxModule,
        ConvertWebPModule,
        VisibleWatermarkModule,
        MetadataWatermarkModule,
        ForensicWatermarkStubModule,
        PerceptualHashModule,
        DuplicateHashModule,
        QRDetectModule,
        OCRStubModule,
        NSFWClassifierStubModule,
        AIImageDetectorStubModule,
        PDFSanitizeStubModule,
        PDFMetadataExtractStubModule,
        RegexDetectorModule,
        RiskScoringModule,
        ExternalModerationServiceStubModule,
    ]:
        registry.register(module)
    return registry
