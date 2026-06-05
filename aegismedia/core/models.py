from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


LegalBasis = Literal[
    "consent",
    "contract",
    "legal_obligation",
    "vital_interests",
    "public_task",
    "legitimate_interest",
]

Sensitivity = Literal["low", "medium", "high"]


class APIConfig(BaseModel):
    bind_host: str = "0.0.0.0"
    internal_only: bool = True
    require_api_key: bool = True


class StorageConfig(BaseModel):
    adapter: Literal["local", "s3_compatible"] = "local"
    base_path: str = "./data/storage"


class DatabaseConfig(BaseModel):
    adapter: Literal["sqlite", "postgres"] = "sqlite"
    path: str = "./data/aegismedia.sqlite"


class CryptoConfig(BaseModel):
    mode: Literal["envelope"] = "envelope"
    dev_master_key_env: str = "AEGISMEDIA_MASTER_KEY"
    user_key_strategy: Literal["per_user"] = "per_user"
    allow_recovery_bundle: bool = True
    deletion_pending_days: int = Field(default=14, ge=0)


class AnalyticsConfig(BaseModel):
    enabled: bool = True
    adapters: list[str] = Field(default_factory=lambda: ["database", "file"])
    future_http_encrypted_adapter: dict[str, Any] = Field(default_factory=lambda: {"enabled": False})


class ProjectConfig(BaseModel):
    id: str
    name: str
    instance_mode: Literal["single_project", "multi_project"] = "single_project"
    api: APIConfig = Field(default_factory=APIConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    crypto: CryptoConfig = Field(default_factory=CryptoConfig)
    analytics: AnalyticsConfig = Field(default_factory=AnalyticsConfig)


class FieldPolicy(BaseModel):
    collect: bool = True
    purpose: str = ""
    legal_basis: LegalBasis | str = ""
    retention: str = ""
    sensitivity: Sensitivity = "low"
    personal_data: bool = False
    exportable: bool = True
    erasable: bool = True
    encryption_scope: str = "media"
    send_to_analytics: bool = False
    used_for_automated_risk_scoring: bool = False
    can_trigger_manual_review: bool = False
    can_trigger_account_level_escalation: bool = False
    public_output: bool = False
    internal_only: bool = True
    notes: str | None = None

    @model_validator(mode="after")
    def collected_fields_must_be_justified(self) -> "FieldPolicy":
        if self.collect:
            missing = [
                name
                for name, value in {
                    "purpose": self.purpose,
                    "legal_basis": self.legal_basis,
                    "retention": self.retention,
                    "encryption_scope": self.encryption_scope,
                }.items()
                if not str(value).strip()
            ]
            if missing:
                raise ValueError(f"collected field missing required policy values: {', '.join(missing)}")
        return self


class MetadataPolicy(BaseModel):
    default_collect: bool = False
    fields: dict[str, FieldPolicy] = Field(default_factory=dict)


class OutputVariantConfig(BaseModel):
    id: str
    width: int | None = Field(default=None, gt=0)
    height: int | None = Field(default=None, gt=0)
    max_width: int | None = Field(default=None, gt=0)
    max_height: int | None = Field(default=None, gt=0)
    mode: str = "fit"
    preserve_aspect_ratio: bool = True
    background: str = "black"
    add_letterbox_text: bool = False
    letterbox_text_template_top: str | None = None
    letterbox_text_template_bottom: str | None = None
    watermark: bool = False
    blur: bool = False


class OutputConfig(BaseModel):
    canonical_format: Literal["webp", "jpeg", "png"] = "webp"
    strip_metadata: bool = True
    variants: list[OutputVariantConfig] = Field(default_factory=list)

    @field_validator("variants")
    @classmethod
    def variants_need_unique_ids(cls, variants: list[OutputVariantConfig]) -> list[OutputVariantConfig]:
        ids = [variant.id for variant in variants]
        if len(ids) != len(set(ids)):
            raise ValueError("output variant ids must be unique")
        return variants


class VisibleWatermarkConfig(BaseModel):
    enabled: bool = False
    text: str = "AegisMedia"
    placement: str = "bottom_right"
    opacity: float = Field(default=0.35, ge=0, le=1)
    margin: int = Field(default=24, ge=0)


class MetadataWatermarkConfig(BaseModel):
    enabled: bool = False
    fields: dict[str, str] = Field(default_factory=dict)


class ForensicWatermarkConfig(BaseModel):
    enabled: bool = False
    module: str = "forensic_watermark_stub"


class WatermarkConfig(BaseModel):
    visible: VisibleWatermarkConfig = Field(default_factory=VisibleWatermarkConfig)
    metadata: MetadataWatermarkConfig = Field(default_factory=MetadataWatermarkConfig)
    forensic: ForensicWatermarkConfig = Field(default_factory=ForensicWatermarkConfig)


class RiskThresholds(BaseModel):
    approve_below: int = Field(default=40, ge=0, le=100)
    review_at_or_above: int = Field(default=40, ge=0, le=100)
    reject_at_or_above: int = Field(default=90, ge=0, le=100)


class ModerationConfig(BaseModel):
    nsfw: dict[str, Any] = Field(default_factory=dict)
    qr: dict[str, Any] = Field(default_factory=dict)
    ocr: dict[str, Any] = Field(default_factory=dict)
    risk_thresholds: RiskThresholds = Field(default_factory=RiskThresholds)


class FlowConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    description: str = ""
    processing_mode: Literal["sync", "async"] = "sync"
    allowed_mime_types: list[str]
    max_file_size_mb: int = Field(default=10, gt=0)
    original_retention_days: int = Field(default=14, ge=0)
    output: OutputConfig = Field(default_factory=OutputConfig)
    watermark: WatermarkConfig = Field(default_factory=WatermarkConfig)
    modules: list[str] = Field(default_factory=list)
    moderation: ModerationConfig = Field(default_factory=ModerationConfig)
    metadata_policy: MetadataPolicy = Field(default_factory=MetadataPolicy)
    export_delete_behavior: dict[str, Any] = Field(default_factory=dict)

    @field_validator("modules")
    @classmethod
    def modules_must_be_unique(cls, modules: list[str]) -> list[str]:
        if len(modules) != len(set(modules)):
            raise ValueError("module list contains duplicates")
        return modules


class AppConfig(BaseModel):
    project: ProjectConfig
    flows: dict[str, FlowConfig]

    @field_validator("flows")
    @classmethod
    def must_define_flows(cls, flows: dict[str, FlowConfig]) -> dict[str, FlowConfig]:
        if not flows:
            raise ValueError("at least one flow must be configured")
        return flows
