from __future__ import annotations

import shutil
from pathlib import Path

from aegismedia.storage.pathing import safe_filename, safe_ref_part


class LocalStorage:
    def __init__(self, base_path: str | Path) -> None:
        self.base_path = Path(base_path)
        self.private_path = self.base_path / "private"
        self.output_path = self.base_path / "outputs"
        self.private_path.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)

    def store_private_copy(self, source_path: Path, project_id: str, media_id: str, filename: str) -> str:
        safe_project = safe_ref_part(project_id)
        safe_media = safe_ref_part(media_id)
        safe_name = safe_filename(filename, fallback="original.bin")
        destination = self.private_path / safe_project / safe_media / safe_name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, destination)
        return self._to_ref(destination)

    def store_output_copy(self, source_path: Path, project_id: str, media_id: str, variant_id: str) -> str:
        safe_project = safe_ref_part(project_id)
        safe_media = safe_ref_part(media_id)
        safe_variant = safe_filename(variant_id, fallback="variant")
        destination = self.output_path / safe_project / safe_media / f"{safe_variant}.webp"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, destination)
        return self._to_ref(destination)

    def resolve_ref(self, storage_ref: str) -> Path:
        candidate = (self.base_path / storage_ref).resolve()
        base = self.base_path.resolve()
        if base not in candidate.parents and candidate != base:
            raise ValueError("storage ref escapes base path")
        return candidate

    def delete_ref(self, storage_ref: str) -> None:
        path = self.resolve_ref(storage_ref)
        if path.exists() and path.is_file():
            path.unlink()

    def _to_ref(self, path: Path) -> str:
        return path.resolve().relative_to(self.base_path.resolve()).as_posix()
