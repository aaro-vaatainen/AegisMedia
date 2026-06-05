from __future__ import annotations

import csv
import json
from io import StringIO
from pathlib import Path

from aegismedia.core.models import AppConfig
from aegismedia.privacy.field_registry import iter_declared_fields


def generate_privacy_manifest(config: AppConfig) -> dict:
    flows = {}
    for flow_id, flow in config.flows.items():
        fields = {}
        for field_name, policy in flow.metadata_policy.fields.items():
            fields[field_name] = {
                "collect": policy.collect,
                "purpose": policy.purpose,
                "legal_basis": policy.legal_basis,
                "retention": policy.retention,
                "sensitivity": policy.sensitivity,
                "personal_data": policy.personal_data,
                "exportable": policy.exportable,
                "erasable": policy.erasable,
                "encryption_scope": policy.encryption_scope,
                "analytics_sharing": policy.send_to_analytics,
                "automated_decision_impact": policy.used_for_automated_risk_scoring,
                "review_triggers": policy.can_trigger_manual_review,
                "account_level_escalation": policy.can_trigger_account_level_escalation,
                "public_output": policy.public_output,
                "internal_only": policy.internal_only,
                "notes": policy.notes,
            }
        flows[flow_id] = {
            "description": flow.description,
            "processing_mode": flow.processing_mode,
            "allowed_mime_types": flow.allowed_mime_types,
            "original_retention_days": flow.original_retention_days,
            "modules": flow.modules,
            "fields": fields,
            "risk_thresholds": flow.moderation.risk_thresholds.model_dump(),
        }
    return {
        "project": {
            "id": config.project.id,
            "name": config.project.name,
            "instance_mode": config.project.instance_mode,
            "internal_only_api": config.project.api.internal_only,
        },
        "flows": flows,
    }


def generate_privacy_summary(config: AppConfig) -> str:
    manifest = generate_privacy_manifest(config)
    lines = [
        f"# AegisMedia Privacy Summary: {config.project.name}",
        "",
        "AegisMedia processes media for configured internal project flows only.",
        "Original media is private by default; public access is limited to cleaned output variants.",
        "",
        "## Flows",
    ]
    for flow_id, flow in manifest["flows"].items():
        personal_fields = [
            name for name, policy in flow["fields"].items() if policy["collect"] and policy["personal_data"]
        ]
        lines.extend(
            [
                f"### {flow_id}",
                f"- Processing mode: {flow['processing_mode']}",
                f"- Original retention: {flow['original_retention_days']} days",
                f"- Modules: {', '.join(flow['modules'])}",
                f"- Personal data fields: {', '.join(personal_fields) if personal_fields else 'none'}",
                "",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def generate_ai_policy_prompt(config: AppConfig) -> str:
    manifest_json = json.dumps(generate_privacy_manifest(config), indent=2, sort_keys=True)
    return (
        "Use the following machine-readable data inventory to draft a privacy policy section. "
        "Do not invent data categories. Include retention, purpose, user rights, export/deletion, "
        "and automated moderation/review information.\n\n"
        "```json\n"
        f"{manifest_json}\n"
        "```\n"
    )


def generate_data_inventory_csv(config: AppConfig) -> str:
    handle = StringIO()
    writer = csv.writer(handle)
    writer.writerow(
        [
            "flow_id",
            "field",
            "collect",
            "purpose",
            "legal_basis",
            "retention",
            "sensitivity",
            "personal_data",
            "exportable",
            "erasable",
            "encryption_scope",
            "send_to_analytics",
            "used_for_automated_risk_scoring",
            "can_trigger_manual_review",
        ]
    )
    for flow_id, field_name, policy in iter_declared_fields(config):
        writer.writerow(
            [
                flow_id,
                field_name,
                policy.collect,
                policy.purpose,
                policy.legal_basis,
                policy.retention,
                policy.sensitivity,
                policy.personal_data,
                policy.exportable,
                policy.erasable,
                policy.encryption_scope,
                policy.send_to_analytics,
                policy.used_for_automated_risk_scoring,
                policy.can_trigger_manual_review,
            ]
        )
    return handle.getvalue()


def write_privacy_files(config: AppConfig, output_dir: str | Path = "./generated/privacy") -> dict[str, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    files = {
        "privacy_manifest.json": output / "privacy_manifest.json",
        "privacy_summary.md": output / "privacy_summary.md",
        "privacy_data_inventory.csv": output / "privacy_data_inventory.csv",
        "ai_privacy_policy_prompt.md": output / "ai_privacy_policy_prompt.md",
        "retention_report.md": output / "retention_report.md",
    }
    files["privacy_manifest.json"].write_text(
        json.dumps(generate_privacy_manifest(config), indent=2, sort_keys=True), encoding="utf-8"
    )
    files["privacy_summary.md"].write_text(generate_privacy_summary(config), encoding="utf-8")
    files["privacy_data_inventory.csv"].write_text(generate_data_inventory_csv(config), encoding="utf-8")
    files["ai_privacy_policy_prompt.md"].write_text(generate_ai_policy_prompt(config), encoding="utf-8")
    files["retention_report.md"].write_text(generate_retention_report(config), encoding="utf-8")
    return files


def generate_retention_report(config: AppConfig) -> str:
    lines = [f"# Retention Report: {config.project.id}", ""]
    for flow_id, field_name, policy in iter_declared_fields(config):
        if policy.collect:
            lines.append(f"- `{flow_id}.{field_name}`: {policy.retention} ({policy.encryption_scope})")
    return "\n".join(lines) + "\n"
