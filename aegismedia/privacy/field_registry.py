from __future__ import annotations

from aegismedia.core.models import AppConfig


def iter_declared_fields(config: AppConfig):
    for flow_id, flow in config.flows.items():
        for field_name, policy in flow.metadata_policy.fields.items():
            yield flow_id, field_name, policy
