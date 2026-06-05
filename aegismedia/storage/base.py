from __future__ import annotations

from pathlib import Path
from typing import Protocol


class StorageAdapter(Protocol):
    def store_private_copy(self, source_path: Path, project_id: str, media_id: str, filename: str) -> str:
        ...

    def store_output_copy(self, source_path: Path, project_id: str, media_id: str, variant_id: str) -> str:
        ...

    def resolve_ref(self, storage_ref: str) -> Path:
        ...

    def delete_ref(self, storage_ref: str) -> None:
        ...
