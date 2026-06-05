from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter
from typing import Any

from aegismedia.core.constants import MODULE_STATUS_PASSED


@dataclass
class ModuleFinding:
    type: str
    severity: str = "info"
    public: bool = False
    message: str = ""
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "severity": self.severity,
            "public": self.public,
            "message": self.message,
            "data": self.data,
        }


@dataclass
class ModuleResult:
    module_name: str
    version: str = "0.1.0"
    status: str = MODULE_STATUS_PASSED
    findings: list[ModuleFinding] = field(default_factory=list)
    extracted_fields: dict[str, Any] = field(default_factory=dict)
    risk_score_delta: int = 0
    public_reason: str | None = None
    internal_reason: str | None = None
    duration_ms: int = 0
    errors: list[str] = field(default_factory=list)
    artifacts_created: list[str] = field(default_factory=list)
    privacy_fields_collected: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "module_name": self.module_name,
            "version": self.version,
            "status": self.status,
            "findings": [finding.to_dict() for finding in self.findings],
            "extracted_fields": self.extracted_fields,
            "risk_score_delta": self.risk_score_delta,
            "public_reason": self.public_reason,
            "internal_reason": self.internal_reason,
            "duration_ms": self.duration_ms,
            "errors": self.errors,
            "artifacts_created": self.artifacts_created,
            "privacy_fields_collected": self.privacy_fields_collected,
        }


@dataclass
class OutputArtifact:
    variant_id: str
    storage_ref: str
    mime_type: str
    width: int
    height: int
    size_bytes: int
    public_access: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "variant_id": self.variant_id,
            "storage_ref": self.storage_ref,
            "mime_type": self.mime_type,
            "width": self.width,
            "height": self.height,
            "size_bytes": self.size_bytes,
            "public_access": self.public_access,
        }


@dataclass
class ProcessingContext:
    media_id: str
    project_id: str
    flow_id: str
    user_id: str
    tenant_id: str | None
    input_file_path: Path
    working_dir: Path
    original_storage_ref: str
    flow_config: Any
    consent_flags: dict[str, Any]
    claimed_profile_context: dict[str, Any]
    request_metadata: dict[str, Any]
    encryption_context: dict[str, Any]
    logger: Any = None
    audit_context: dict[str, Any] = field(default_factory=dict)
    current_file_path: Path | None = None
    collected_fields: dict[str, Any] = field(default_factory=dict)
    findings: list[ModuleFinding] = field(default_factory=list)
    module_results: list[ModuleResult] = field(default_factory=list)
    outputs: list[OutputArtifact] = field(default_factory=list)
    risk_score: int = 0
    decision_recommendation: str = "approve"
    public_reasons: list[str] = field(default_factory=list)
    internal_reasons: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.current_file_path is None:
            self.current_file_path = self.input_file_path

    def collect_field(self, name: str, value: Any, source_module: str) -> bool:
        policy = self.flow_config.metadata_policy.fields.get(name)
        if policy is None or not policy.collect:
            self.findings.append(
                ModuleFinding(
                    type="undocumented_field_not_collected",
                    severity="warning",
                    message=f"{source_module} produced undocumented field {name}; value was not stored.",
                    data={"field": name, "module": source_module},
                )
            )
            return False
        self.collected_fields[name] = value
        return True


class module_timer:
    def __init__(self) -> None:
        self.started = 0.0
        self.duration_ms = 0

    def __enter__(self) -> "module_timer":
        self.started = perf_counter()
        return self

    def __exit__(self, *_args: object) -> None:
        self.duration_ms = int((perf_counter() - self.started) * 1000)
