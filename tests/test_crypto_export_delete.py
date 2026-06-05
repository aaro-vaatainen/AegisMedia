from pathlib import Path

from PIL import Image

from aegismedia.crypto.export_bundle import create_user_export_bundle
from tests.test_flow_engine import build_engine


def test_export_and_deletion_pending_flow(tmp_path: Path):
    engine = build_engine(tmp_path)
    image_path = tmp_path / "input.jpg"
    Image.new("RGB", (256, 256), (200, 120, 40)).save(image_path, "JPEG")

    engine.process_file(
        image_path,
        original_filename="input.jpg",
        flow_id="profile_avatar",
        user_id="export-user",
    )
    bundle = create_user_export_bundle(engine.db, engine.key_manager, "export-user", tmp_path / "exports")
    assert bundle.exists()

    engine.db.mark_user_deletion_pending("export-user", "2099-01-01T00:00:00+00:00")
    media = engine.db.list_user_media("export-user")
    assert media[0]["status"] == "deleted_pending"
