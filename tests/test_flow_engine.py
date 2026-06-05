from pathlib import Path

from PIL import Image

from aegismedia.core.config_loader import load_config
from aegismedia.core.flow_engine import FlowEngine
from aegismedia.core.module_registry import build_default_registry
from aegismedia.crypto.key_manager import KeyManager
from aegismedia.db.sqlite import SQLiteDatabase
from aegismedia.storage.local import LocalStorage


def build_engine(tmp_path: Path) -> FlowEngine:
    config = load_config("config/aegismedia.example.yaml")
    config.project.storage.base_path = str(tmp_path / "storage")
    config.project.database.path = str(tmp_path / "aegismedia.sqlite")
    db = SQLiteDatabase(config.project.database.path)
    db.init_db()
    storage = LocalStorage(config.project.storage.base_path)
    return FlowEngine(
        config=config,
        registry=build_default_registry(),
        storage=storage,
        db=db,
        key_manager=KeyManager(config.project.crypto.dev_master_key_env),
        work_base_path=tmp_path / "work",
    )


def test_image_pipeline_creates_webp_outputs(tmp_path):
    engine = build_engine(tmp_path)
    image_path = tmp_path / "input.jpg"
    Image.new("RGB", (640, 480), (10, 120, 90)).save(image_path, "JPEG", exif=b"")

    result = engine.process_file(
        image_path,
        original_filename="input.jpg",
        flow_id="profile_avatar",
        user_id="user-1",
        username="demo",
    )

    assert result["status"] == "approved"
    assert {output["variant_id"] for output in result["outputs"]} == {"avatar_512", "avatar_128"}
    for output in result["outputs"]:
        output_path = engine.storage.resolve_ref(output["storage_ref"])
        with Image.open(output_path) as generated:
            assert generated.format == "WEBP"
            assert generated.getexif() == {}


def test_regex_hit_routes_post_image_to_review(tmp_path):
    engine = build_engine(tmp_path)
    image_path = tmp_path / "input.png"
    Image.new("RGB", (640, 480), (80, 40, 140)).save(image_path, "PNG")

    result = engine.process_file(
        image_path,
        original_filename="input.png",
        flow_id="post_image",
        user_id="user-2",
        username="demo",
        upstream_context={"bio": "join t.me/example"},
    )

    assert result["status"] == "awaiting_review"
    assert result["risk_score"] >= 40
    assert engine.db.list_review_queue()
