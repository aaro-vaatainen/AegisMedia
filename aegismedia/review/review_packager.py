from __future__ import annotations


def build_review_package(media: dict, outputs: list[dict], analysis: list[dict]) -> dict:
    return {
        "media": media,
        "outputs": outputs,
        "analysis": analysis,
    }
