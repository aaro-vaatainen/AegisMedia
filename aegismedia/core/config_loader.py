from __future__ import annotations

from pathlib import Path

import yaml

from aegismedia.core.errors import ConfigError
from aegismedia.core.models import AppConfig


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML in {config_path}: {exc}") from exc
    try:
        return AppConfig.model_validate(raw)
    except Exception as exc:
        raise ConfigError(f"Invalid AegisMedia config {config_path}: {exc}") from exc
