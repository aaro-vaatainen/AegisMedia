from __future__ import annotations

import json
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from aegismedia.core.constants import (
    DECISION_APPROVE,
    DECISION_REJECT,
    DECISION_REVIEW,
    MEDIA_STATUS_APPROVED,
    MEDIA_STATUS_AWAITING_REVIEW,
    MEDIA_STATUS_FAILED,
    MEDIA_STATUS_PROCESSING,
    MEDIA_STATUS_REJECTED,
    MEDIA_STATUS_STORED_ORIGINAL,
    MODULE_STATUS_FAILED,
    REVIEW_APPROVED_BY_POLICY,
    REVIEW_AWAITING,
    REVIEW_NOT_REQUIRED,
    REVIEW_REJECTED_BY_POLICY,
)
from aegismedia.core.errors import ProcessingError
from aegismedia.core.models import AppConfig, OutputVariantConfig, VisibleWatermarkConfig
from aegismedia.core.module_registry import ModuleRegistry
from aegismedia.core.result_types import ModuleFinding, ModuleResult, OutputArtifact, ProcessingContext, module_timer
from aegismedia.db.sqlite import utcnow_iso
from aegismedia.modules.image._utils import open_oriented_rgb, sniff_mime


class FlowEngine:
    def __init__(
        self,
        config: AppConfig,
        registry: ModuleRegistry,
        storage: object,
        db: object,
        key_manager: object,
        work_base_path: str | Path = "./data/work",
    ) -> None:
        self.config = config
        self.registry = registry
        self.storage = storage
        self.db = db
        self.key_manager = key_manager
        self.work_base_path = Path(work_base_path)
        self.work_base_path.mkdir(parents=True, exist_ok=True)

    def process_file(
        self,
        input_path: str | Path,
        original_filename: str,
        flow_id: str,
        user_id: str,
        tenant_id: str | None = None,
        username: str | None = None,
        claimed_country: str | None = None,
        claimed_region: str | None = None,
        consent_flags: dict[str, Any] | None = None,
        upstream_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        source_path = Path(input_path)
        if flow_id not in self.config.flows:
            raise ProcessingError(f"Unknown flow_id: {flow_id}")
        flow = self.config.flows[flow_id]
        size_bytes = source_path.stat().st_size
        max_bytes = flow.max_file_size_mb * 1024 * 1024
        if size_bytes > max_bytes:
            raise ProcessingError(f"File exceeds flow limit of {flow.max_file_size_mb} MB")

        media_id = uuid.uuid4().hex
        project_id = self.config.project.id
        work_dir = self.work_base_path / media_id
        work_dir.mkdir(parents=True, exist_ok=True)
        working_input = work_dir / "input.bin"
        shutil.copy2(source_path, working_input)

        original_storage_ref = self.storage.store_private_copy(
            source_path=source_path,
            project_id=project_id,
            media_id=media_id,
            filename=original_filename,
        )
        detected_mime = sniff_mime(source_path)

        self.key_manager.get_or_create_user_fernet(self.db, user_id)
        self.db.create_media_item(
            {
                "id": media_id,
                "project_id": project_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "flow_id": flow_id,
                "original_filename": original_filename,
                "original_mime": detected_mime,
                "original_size_bytes": size_bytes,
                "status": MEDIA_STATUS_STORED_ORIGINAL,
                "review_status": REVIEW_NOT_REQUIRED,
                "risk_score": 0,
                "original_storage_ref": original_storage_ref,
            }
        )
        self._audit(
            "media.received",
            user_id=user_id,
            media_id=media_id,
            payload={"flow_id": flow_id, "original_size_bytes": size_bytes},
        )
        self.db.update_media_status(media_id, MEDIA_STATUS_PROCESSING, REVIEW_NOT_REQUIRED, 0)

        context = ProcessingContext(
            media_id=media_id,
            project_id=project_id,
            flow_id=flow_id,
            user_id=user_id,
            tenant_id=tenant_id,
            input_file_path=working_input,
            working_dir=work_dir,
            original_storage_ref=original_storage_ref,
            flow_config=flow,
            consent_flags=consent_flags or {},
            claimed_profile_context={
                "username": username,
                "claimed_country": claimed_country,
                "claimed_region": claimed_region,
            },
            request_metadata={
                "original_filename": original_filename,
                "upstream_context": upstream_context or {},
            },
            encryption_context={"project_id": project_id, "user_id": user_id},
            audit_context={"actor": "system"},
        )

        terminal_failure: ModuleResult | None = None
        for module_name in flow.modules:
            try:
                module = self.registry.create(module_name)
            except KeyError as exc:
                terminal_failure = ModuleResult(
                    module_name=module_name,
                    status=MODULE_STATUS_FAILED,
                    errors=[str(exc)],
                    public_reason="Processing module is unavailable.",
                    internal_reason=str(exc),
                )
                self._store_module_result(context, terminal_failure)
                break

            before_findings = len(context.findings)
            try:
                with module_timer() as timer:
                    result = module.run(context)
                result.duration_ms = result.duration_ms or timer.duration_ms
            except Exception as exc:
                result = ModuleResult(
                    module_name=module_name,
                    status=MODULE_STATUS_FAILED,
                    errors=[str(exc)],
                    findings=[
                        ModuleFinding(
                            type="module_exception",
                            severity="error",
                            message=f"{module_name} failed during processing.",
                            data={"error": str(exc)},
                        )
                    ],
                    public_reason="File could not be processed.",
                    internal_reason=str(exc),
                )

            new_context_findings = context.findings[before_findings:]
            result.findings = result.findings + new_context_findings
            context.findings = context.findings[:before_findings] + result.findings
            context.module_results.append(result)
            self._store_module_result(context, result)
            self._audit(
                "media.module_completed",
                user_id=user_id,
                media_id=media_id,
                payload={"module_name": module_name, "status": result.status},
            )
            if result.status == MODULE_STATUS_FAILED:
                terminal_failure = result
                break

        if terminal_failure:
            status = MEDIA_STATUS_REJECTED if terminal_failure.public_reason else MEDIA_STATUS_FAILED
            review_status = REVIEW_REJECTED_BY_POLICY if status == MEDIA_STATUS_REJECTED else REVIEW_NOT_REQUIRED
            context.public_reasons.append(terminal_failure.public_reason or "Processing failed.")
            context.internal_reasons.append(terminal_failure.internal_reason or "Module failure.")
            self.db.update_media_status(media_id, status, review_status, context.risk_score)
            self._audit(
                "media.rejected" if status == MEDIA_STATUS_REJECTED else "media.failed",
                user_id=user_id,
                media_id=media_id,
                payload={"reason": terminal_failure.to_dict()},
            )
            return self._response(context, status, review_status, job_id=None)

        if not any(result.module_name == "risk_scoring" for result in context.module_results):
            from aegismedia.core.policy_engine import PolicyEngine

            decision = PolicyEngine().score(context)
            context.risk_score = int(decision["risk_score"])
            context.decision_recommendation = str(decision["decision"])
            context.public_reasons.extend(decision["public_reasons"])
            context.internal_reasons.extend(decision["internal_reasons"])

        review_status = REVIEW_APPROVED_BY_POLICY
        status = MEDIA_STATUS_APPROVED
        if context.decision_recommendation == DECISION_REJECT:
            review_status = REVIEW_REJECTED_BY_POLICY
            status = MEDIA_STATUS_REJECTED
        elif context.decision_recommendation == DECISION_REVIEW:
            review_status = REVIEW_AWAITING
            status = MEDIA_STATUS_AWAITING_REVIEW

        if context.decision_recommendation != DECISION_REJECT:
            self._generate_outputs(context)
            for artifact in context.outputs:
                self.db.add_output(
                    {
                        "id": uuid.uuid4().hex,
                        "media_id": media_id,
                        "variant_id": artifact.variant_id,
                        "storage_ref": artifact.storage_ref,
                        "mime_type": artifact.mime_type,
                        "width": artifact.width,
                        "height": artifact.height,
                        "size_bytes": artifact.size_bytes,
                        "public_access": 1 if status == MEDIA_STATUS_APPROVED else 0,
                    }
                )
            self._audit(
                "media.output_generated",
                user_id=user_id,
                media_id=media_id,
                payload={"variants": [artifact.variant_id for artifact in context.outputs]},
            )

        if context.decision_recommendation == DECISION_REVIEW:
            self.db.add_review_item(
                {
                    "id": uuid.uuid4().hex,
                    "media_id": media_id,
                    "status": REVIEW_AWAITING,
                    "risk_score": context.risk_score,
                    "review_payload_ref": None,
                }
            )
            self._audit("media.awaiting_review", user_id=user_id, media_id=media_id, payload={})
        elif context.decision_recommendation == DECISION_REJECT:
            self._audit("media.rejected", user_id=user_id, media_id=media_id, payload={"risk_score": context.risk_score})
        else:
            self._audit("media.approved", user_id=user_id, media_id=media_id, payload={"risk_score": context.risk_score})

        self.db.update_media_status(media_id, status, review_status, context.risk_score)
        return self._response(context, status, review_status, job_id=None)

    def _store_module_result(self, context: ProcessingContext, result: ModuleResult) -> None:
        encrypted_findings = self.key_manager.encrypt_json_for_user(
            self.db, context.user_id, [finding.to_dict() for finding in result.findings]
        )
        encrypted_fields = self.key_manager.encrypt_json_for_user(self.db, context.user_id, result.extracted_fields)
        self.db.add_analysis_result(
            {
                "id": uuid.uuid4().hex,
                "media_id": context.media_id,
                "module_name": result.module_name,
                "module_version": result.version,
                "status": result.status,
                "findings_json": encrypted_findings,
                "extracted_fields_json": encrypted_fields,
                "risk_score_delta": result.risk_score_delta,
                "duration_ms": result.duration_ms,
            }
        )

    def _generate_outputs(self, context: ProcessingContext) -> None:
        source = context.current_file_path or context.input_file_path
        base_image = open_oriented_rgb(source)
        if not context.flow_config.output.variants:
            default_variant = OutputVariantConfig(id="clean", max_width=2048, max_height=2048, mode="fit")
            variants = [default_variant]
        else:
            variants = context.flow_config.output.variants

        for variant in variants:
            output_image = self._render_variant(base_image, variant, context)
            if variant.blur:
                output_image = output_image.filter(ImageFilter.GaussianBlur(radius=max(2, output_image.width // 24)))
            if variant.watermark and context.flow_config.watermark.visible.enabled:
                output_image = self._apply_visible_watermark(
                    output_image, context.flow_config.watermark.visible, context
                )

            output_path = context.working_dir / f"{variant.id}.webp"
            output_image.save(output_path, format="WEBP", quality=88, method=6)
            storage_ref = self.storage.store_output_copy(
                output_path, context.project_id, context.media_id, variant.id
            )
            context.outputs.append(
                OutputArtifact(
                    variant_id=variant.id,
                    storage_ref=storage_ref,
                    mime_type="image/webp",
                    width=output_image.width,
                    height=output_image.height,
                    size_bytes=output_path.stat().st_size,
                    public_access=context.decision_recommendation == DECISION_APPROVE,
                )
            )

    def _render_variant(self, image: Image.Image, variant: OutputVariantConfig, context: ProcessingContext) -> Image.Image:
        if variant.width and variant.height:
            if variant.mode in {"cover", "crop"}:
                return ImageOps.fit(image, (variant.width, variant.height), method=Image.Resampling.LANCZOS)
            if variant.mode in {"letterbox", "letterbox_or_crop", "contain"}:
                return self._letterbox(image, variant, context)
            resized = image.copy()
            resized.thumbnail((variant.width, variant.height), Image.Resampling.LANCZOS)
            return resized

        resized = image.copy()
        max_width = variant.max_width or image.width
        max_height = variant.max_height or image.height
        if variant.preserve_aspect_ratio:
            resized.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            return resized
        return resized.resize((max_width, max_height), Image.Resampling.LANCZOS)

    def _letterbox(self, image: Image.Image, variant: OutputVariantConfig, context: ProcessingContext) -> Image.Image:
        assert variant.width is not None and variant.height is not None
        background = Image.new("RGB", (variant.width, variant.height), variant.background or "black")
        contained = ImageOps.contain(image, (variant.width, variant.height), Image.Resampling.LANCZOS)
        x = (variant.width - contained.width) // 2
        y = (variant.height - contained.height) // 2
        background.paste(contained, (x, y))

        if variant.add_letterbox_text:
            draw = ImageDraw.Draw(background)
            font = ImageFont.load_default()
            top_text = self._render_template(variant.letterbox_text_template_top or "", context)
            bottom_text = self._render_template(variant.letterbox_text_template_bottom or "", context)
            if top_text:
                self._draw_centered_text(draw, top_text, font, variant.width, 28)
            if bottom_text:
                bbox = draw.textbbox((0, 0), bottom_text, font=font)
                self._draw_centered_text(draw, bottom_text, font, variant.width, variant.height - (bbox[3] - bbox[1]) - 28)
        return background

    def _draw_centered_text(self, draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, width: int, y: int) -> None:
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        draw.text(((width - text_width) // 2, y), text, fill="white", font=font)

    def _apply_visible_watermark(
        self, image: Image.Image, config: VisibleWatermarkConfig, context: ProcessingContext
    ) -> Image.Image:
        text = self._render_template(config.text, context)
        if not text:
            return image
        base = image.convert("RGBA")
        overlay = Image.new("RGBA", base.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        margin = config.margin
        if config.placement == "bottom_left":
            xy = (margin, base.height - text_height - margin)
        elif config.placement == "top_left":
            xy = (margin, margin)
        elif config.placement == "top_right":
            xy = (base.width - text_width - margin, margin)
        else:
            xy = (base.width - text_width - margin, base.height - text_height - margin)
        alpha = int(255 * config.opacity)
        draw.text(xy, text, fill=(255, 255, 255, alpha), font=font)
        return Image.alpha_composite(base, overlay).convert("RGB")

    def _render_template(self, template: str, context: ProcessingContext) -> str:
        values = {
            "username": context.claimed_profile_context.get("username") or context.user_id,
            "project": context.project_id,
            "flow": context.flow_id,
        }
        rendered = template
        for key, value in values.items():
            rendered = rendered.replace(f"@{{{key}}}", str(value))
            rendered = rendered.replace(f"{{{key}}}", str(value))
        return rendered

    def _response(
        self,
        context: ProcessingContext,
        status: str,
        review_status: str,
        job_id: str | None,
    ) -> dict[str, Any]:
        return {
            "media_id": context.media_id,
            "project_id": context.project_id,
            "flow_id": context.flow_id,
            "status": status,
            "processing_mode": context.flow_config.processing_mode,
            "job_id": job_id,
            "public_message": "; ".join(dict.fromkeys(context.public_reasons)) or None,
            "outputs": [
                {
                    **artifact.to_dict(),
                    "url": f"/v1/media/{context.media_id}/outputs/{artifact.variant_id}",
                }
                for artifact in context.outputs
            ],
            "review_status": review_status,
            "risk_score": context.risk_score,
            "analysis_summary": {
                "modules": [result.to_dict() for result in context.module_results],
                "collected_fields": sorted(context.collected_fields),
                "internal_reasons": context.internal_reasons,
            },
        }

    def _audit(self, event_type: str, user_id: str | None, media_id: str | None, payload: dict[str, Any]) -> None:
        self.db.add_audit_event(
            {
                "id": uuid.uuid4().hex,
                "event_type": event_type,
                "project_id": self.config.project.id,
                "user_id": user_id,
                "media_id": media_id,
                "actor": "system",
                "payload_json": json.dumps(payload, ensure_ascii=True, sort_keys=True, default=str),
                "created_at": utcnow_iso(),
            }
        )
