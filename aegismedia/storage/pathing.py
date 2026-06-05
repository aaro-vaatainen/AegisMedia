from __future__ import annotations

import re
from pathlib import Path


SAFE_NAME_PATTERN = re.compile(r"[^A-Za-z0-9_.-]+")


def safe_filename(name: str, fallback: str = "file") -> str:
    cleaned = SAFE_NAME_PATTERN.sub("_", Path(name).name).strip("._")
    return cleaned or fallback


def safe_ref_part(value: str) -> str:
    cleaned = SAFE_NAME_PATTERN.sub("_", value).strip("._")
    if not cleaned:
        raise ValueError("empty storage ref segment")
    return cleaned
