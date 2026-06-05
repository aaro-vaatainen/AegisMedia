from __future__ import annotations

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.policy_engine import PolicyEngine
from aegismedia.core.result_types import ModuleResult, ProcessingContext


class RiskScoringModule(BaseModule):
    name = "risk_scoring"
    module_type = "classifier"

    def run(self, context: ProcessingContext) -> ModuleResult:
        decision = PolicyEngine().score(context)
        context.risk_score = decision["risk_score"]
        context.decision_recommendation = decision["decision"]
        context.public_reasons.extend(decision["public_reasons"])
        context.internal_reasons.extend(decision["internal_reasons"])
        extracted_fields = {}
        if context.collect_field("risk_score", decision["risk_score"], self.name):
            extracted_fields["risk_score"] = decision["risk_score"]
        if context.collect_field("decision_recommendation", decision["decision"], self.name):
            extracted_fields["decision_recommendation"] = decision["decision"]
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            risk_score_delta=decision["risk_score"],
            extracted_fields=extracted_fields,
            public_reason="; ".join(decision["public_reasons"]) or None,
            internal_reason="; ".join(decision["internal_reasons"]) or None,
            privacy_fields_collected=list(extracted_fields),
        )
