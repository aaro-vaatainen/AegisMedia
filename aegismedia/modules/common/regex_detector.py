from __future__ import annotations

import re

from aegismedia.core.module_registry import BaseModule
from aegismedia.core.result_types import ModuleFinding, ModuleResult, ProcessingContext


PATTERNS = {
    "phone_number": re.compile(r"\+?\d[\d\s().-]{7,}\d"),
    "telegram": re.compile(r"(?:t\.me/|telegram)", re.I),
    "discord_invite": re.compile(r"(?:discord\.gg/|discord\.com/invite/)", re.I),
    "external_payment_link": re.compile(r"(?:paypal\.me|cash\.app|venmo\.com|revolut\.me)", re.I),
}


class RegexDetectorModule(BaseModule):
    name = "regex_detector"
    module_type = "detector"

    def run(self, context: ProcessingContext) -> ModuleResult:
        searchable = " ".join(
            [
                str(context.request_metadata.get("original_filename", "")),
                str(context.claimed_profile_context.get("username", "")),
                str(context.request_metadata.get("upstream_context", "")),
            ]
        )
        findings = []
        hits = []
        for name, pattern in PATTERNS.items():
            if pattern.search(searchable):
                hits.append(name)
                findings.append(
                    ModuleFinding(
                        type="regex_hit",
                        severity="warning",
                        public=False,
                        message=f"Pattern detected: {name}",
                        data={"pattern": name},
                    )
                )
        extracted = {}
        if hits and context.collect_field("regex_hits", hits, self.name):
            extracted["regex_hits"] = hits
        return ModuleResult(
            module_name=self.name,
            version=self.version,
            findings=findings,
            extracted_fields=extracted,
            risk_score_delta=20 if hits else 0,
            privacy_fields_collected=list(extracted),
        )
