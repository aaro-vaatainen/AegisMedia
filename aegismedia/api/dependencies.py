from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from aegismedia.core.config_loader import load_config
from aegismedia.core.flow_engine import FlowEngine
from aegismedia.core.module_registry import build_default_registry
from aegismedia.crypto.key_manager import KeyManager
from aegismedia.db.sqlite import SQLiteDatabase
from aegismedia.storage.local import LocalStorage


@dataclass
class Runtime:
    config_path: Path
    config: object
    db: SQLiteDatabase
    storage: LocalStorage
    key_manager: KeyManager
    engine: FlowEngine
    upload_tmp_path: Path


_runtime: Runtime | None = None


def get_runtime() -> Runtime:
    global _runtime
    if _runtime is not None:
        return _runtime

    config_path = Path(os.getenv("AEGISMEDIA_CONFIG", "config/aegismedia.example.yaml"))
    config = load_config(config_path)
    if config.project.storage.adapter != "local":
        raise RuntimeError("Only local storage is implemented in the MVP runtime.")
    if config.project.database.adapter != "sqlite":
        raise RuntimeError("Only SQLite database is implemented in the MVP runtime.")

    db = SQLiteDatabase(config.project.database.path)
    db.init_db()
    storage = LocalStorage(config.project.storage.base_path)
    key_manager = KeyManager(config.project.crypto.dev_master_key_env)
    registry = build_default_registry()
    engine = FlowEngine(config, registry, storage, db, key_manager)
    upload_tmp_path = Path("./data/tmp_uploads")
    upload_tmp_path.mkdir(parents=True, exist_ok=True)

    _runtime = Runtime(
        config_path=config_path,
        config=config,
        db=db,
        storage=storage,
        key_manager=key_manager,
        engine=engine,
        upload_tmp_path=upload_tmp_path,
    )
    return _runtime


def reset_runtime() -> None:
    global _runtime
    _runtime = None
