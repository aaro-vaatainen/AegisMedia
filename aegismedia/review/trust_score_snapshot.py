from __future__ import annotations


def build_trust_score_snapshot(user_id: str) -> dict:
    return {
        "user_id": user_id,
        "trust_score": None,
        "source": "stub",
        "notes": "Upstream trust score integration is not implemented in the MVP.",
    }
