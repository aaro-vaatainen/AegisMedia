from __future__ import annotations

from typing import Protocol


class DatabaseAdapter(Protocol):
    def init_db(self) -> None:
        ...
