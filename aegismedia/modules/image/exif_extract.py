from __future__ import annotations

from fractions import Fraction
from typing import Any

from PIL import ExifTags, Image

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


TAGS = {value: key for key, value in ExifTags.TAGS.items()}
GPS_TAGS = ExifTags.GPSTAGS


def _rational_to_float(value: Any) -> float:
    if isinstance(value, tuple) and len(value) == 2:
        return float(Fraction(value[0], value[1]))
    return float(value)


def _gps_coord(values: Any, ref: str) -> float:
    degrees = _rational_to_float(values[0])
    minutes = _rational_to_float(values[1])
    seconds = _rational_to_float(values[2])
    coord = degrees + minutes / 60 + seconds / 3600
    if ref in ("S", "W"):
        coord = -coord
    return coord


class ExifExtractModule(BaseModule):
    name = "exif_extract"
    module_type = "extractor"
    supported_file_types = ["image/jpeg", "image/webp"]

    def run(self, context: ProcessingContext) -> ModuleResult:
        extracted: dict[str, Any] = {}
        findings: list[ModuleFinding] = []
        with Image.open(context.input_file_path) as image:
            exif = image.getexif()
            if not exif:
                if context.collect_field("gps_present", False, self.name):
                    extracted["gps_present"] = False
                return ModuleResult(
                    module_name=self.name,
                    version=self.version,
                    findings=[ModuleFinding(type="exif_absent", message="No EXIF metadata found.")],
                    extracted_fields=extracted,
                    privacy_fields_collected=list(extracted),
                )

            make = exif.get(TAGS.get("Make"))
            model = exif.get(TAGS.get("Model"))
            dt_original = exif.get(TAGS.get("DateTimeOriginal"))
            candidates = {
                "camera_make": str(make).strip() if make else None,
                "camera_model": str(model).strip() if model else None,
                "exif_datetime_original": str(dt_original).strip() if dt_original else None,
            }
            for name, value in candidates.items():
                if value is not None and context.collect_field(name, value, self.name):
                    extracted[name] = value

            gps_info = exif.get(TAGS.get("GPSInfo"))
            gps_present = bool(gps_info)
            if context.collect_field("gps_present", gps_present, self.name):
                extracted["gps_present"] = gps_present

            if gps_info:
                decoded_gps = {GPS_TAGS.get(key, key): value for key, value in gps_info.items()}
                try:
                    lat = _gps_coord(decoded_gps["GPSLatitude"], decoded_gps["GPSLatitudeRef"])
                    lon = _gps_coord(decoded_gps["GPSLongitude"], decoded_gps["GPSLongitudeRef"])
                    gps_exact = {"lat": round(lat, 7), "lon": round(lon, 7)}
                    if context.collect_field("gps_exact", gps_exact, self.name):
                        extracted["gps_exact"] = gps_exact
                except Exception as exc:
                    findings.append(
                        ModuleFinding(
                            type="gps_parse_failed",
                            severity="warning",
                            message="GPS EXIF exists but could not be parsed.",
                            data={"error": str(exc)},
                        )
                    )

        return ModuleResult(
            module_name=self.name,
            version=self.version,
            findings=findings,
            extracted_fields=extracted,
            privacy_fields_collected=list(extracted),
        )
