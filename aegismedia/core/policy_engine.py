from __future__ import annotations

from aegismedia.core.constants import DECISION_APPROVE, DECISION_REJECT, DECISION_REVIEW
from aegismedia.core.result_types import ProcessingContext


class PolicyEngine:
    def score(self, context: ProcessingContext) -> dict[str, object]:
        score = 0
        public_reasons: list[str] = []
        internal_reasons: list[str] = []

        for result in context.module_results:
            if result.module_name == "risk_scoring":
                continue
            score += max(0, result.risk_score_delta)
            for finding in result.findings:
                if finding.type == "regex_hit":
                    score += 20
                    internal_reasons.append(f"Regex hit: {finding.data.get('pattern')}")
                elif finding.type == "qr_found":
                    score += 50
                    public_reason = context.flow_config.moderation.qr.get(
                        "public_reason", "Image contains a QR code."
                    )
                    public_reasons.append(public_reason)
                    internal_reasons.append("QR code detected.")
                elif finding.type in {"gps_mismatch", "duplicate_match"}:
                    score += 25
                    internal_reasons.append(finding.message or finding.type)
                if finding.public and finding.message:
                    public_reasons.append(finding.message)

        score = max(0, min(100, score))
        thresholds = context.flow_config.moderation.risk_thresholds
        if score >= thresholds.reject_at_or_above:
            decision = DECISION_REJECT
        elif score >= thresholds.review_at_or_above:
            decision = DECISION_REVIEW
        else:
            decision = DECISION_APPROVE

        if not internal_reasons:
            internal_reasons.append("Risk score calculated from configured module findings.")

        return {
            "risk_score": score,
            "decision": decision,
            "public_reasons": sorted(set(public_reasons)),
            "internal_reasons": sorted(set(internal_reasons)),
        }
