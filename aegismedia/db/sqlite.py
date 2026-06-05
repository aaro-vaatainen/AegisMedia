from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utcnow_iso() -> str:
    return datetime.now(UTC).isoformat()


class SQLiteDatabase:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS media_items (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    tenant_id TEXT,
                    user_id TEXT NOT NULL,
                    flow_id TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    original_mime TEXT,
                    original_size_bytes INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    review_status TEXT NOT NULL,
                    risk_score INTEGER NOT NULL DEFAULT 0,
                    original_storage_ref TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    deletion_pending_until TEXT,
                    deleted_at TEXT
                );

                CREATE TABLE IF NOT EXISTS media_outputs (
                    id TEXT PRIMARY KEY,
                    media_id TEXT NOT NULL REFERENCES media_items(id) ON DELETE CASCADE,
                    variant_id TEXT NOT NULL,
                    storage_ref TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    public_access INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS analysis_results (
                    id TEXT PRIMARY KEY,
                    media_id TEXT NOT NULL REFERENCES media_items(id) ON DELETE CASCADE,
                    module_name TEXT NOT NULL,
                    module_version TEXT NOT NULL,
                    status TEXT NOT NULL,
                    findings_json TEXT NOT NULL,
                    extracted_fields_json TEXT NOT NULL,
                    risk_score_delta INTEGER NOT NULL DEFAULT 0,
                    duration_ms INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS user_keys (
                    user_id TEXT PRIMARY KEY,
                    encrypted_user_key TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    deletion_pending_until TEXT
                );

                CREATE TABLE IF NOT EXISTS audit_events (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    user_id TEXT,
                    media_id TEXT,
                    actor TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS review_items (
                    id TEXT PRIMARY KEY,
                    media_id TEXT NOT NULL REFERENCES media_items(id) ON DELETE CASCADE,
                    status TEXT NOT NULL,
                    risk_score INTEGER NOT NULL,
                    review_payload_ref TEXT,
                    admin_decision TEXT,
                    admin_note TEXT,
                    created_at TEXT NOT NULL,
                    decided_at TEXT
                );
                """
            )

    def create_media_item(self, item: dict[str, Any]) -> None:
        now = utcnow_iso()
        values = {
            **item,
            "created_at": item.get("created_at", now),
            "updated_at": item.get("updated_at", now),
            "deletion_pending_until": item.get("deletion_pending_until"),
            "deleted_at": item.get("deleted_at"),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO media_items (
                    id, project_id, tenant_id, user_id, flow_id, original_filename,
                    original_mime, original_size_bytes, status, review_status, risk_score,
                    original_storage_ref, created_at, updated_at, deletion_pending_until, deleted_at
                ) VALUES (
                    :id, :project_id, :tenant_id, :user_id, :flow_id, :original_filename,
                    :original_mime, :original_size_bytes, :status, :review_status, :risk_score,
                    :original_storage_ref, :created_at, :updated_at, :deletion_pending_until, :deleted_at
                )
                """,
                values,
            )

    def update_media_status(self, media_id: str, status: str, review_status: str, risk_score: int) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE media_items
                SET status = ?, review_status = ?, risk_score = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, review_status, risk_score, utcnow_iso(), media_id),
            )

    def set_media_deleted(self, media_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE media_items SET status = 'deleted', deleted_at = ?, updated_at = ? WHERE id = ?",
                (utcnow_iso(), utcnow_iso(), media_id),
            )

    def get_media(self, media_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM media_items WHERE id = ?", (media_id,)).fetchone()
        return dict(row) if row else None

    def list_user_media(self, user_id: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM media_items WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def add_output(self, output: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO media_outputs (
                    id, media_id, variant_id, storage_ref, mime_type, width, height,
                    size_bytes, public_access, created_at
                ) VALUES (
                    :id, :media_id, :variant_id, :storage_ref, :mime_type, :width, :height,
                    :size_bytes, :public_access, :created_at
                )
                """,
                {**output, "created_at": output.get("created_at", utcnow_iso())},
            )

    def set_outputs_public(self, media_id: str, public_access: bool) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE media_outputs SET public_access = ? WHERE media_id = ?",
                (1 if public_access else 0, media_id),
            )

    def list_outputs(self, media_id: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM media_outputs WHERE media_id = ? ORDER BY variant_id", (media_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_output(self, media_id: str, variant_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM media_outputs WHERE media_id = ? AND variant_id = ?",
                (media_id, variant_id),
            ).fetchone()
        return dict(row) if row else None

    def add_analysis_result(self, result: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO analysis_results (
                    id, media_id, module_name, module_version, status, findings_json,
                    extracted_fields_json, risk_score_delta, duration_ms, created_at
                ) VALUES (
                    :id, :media_id, :module_name, :module_version, :status, :findings_json,
                    :extracted_fields_json, :risk_score_delta, :duration_ms, :created_at
                )
                """,
                {**result, "created_at": result.get("created_at", utcnow_iso())},
            )

    def list_analysis(self, media_id: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM analysis_results WHERE media_id = ? ORDER BY created_at", (media_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_user_key(self, user_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM user_keys WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def upsert_user_key(
        self, user_id: str, encrypted_user_key: str, status: str = "active", deletion_pending_until: str | None = None
    ) -> None:
        now = utcnow_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO user_keys (user_id, encrypted_user_key, status, created_at, deletion_pending_until)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    encrypted_user_key = excluded.encrypted_user_key,
                    status = excluded.status,
                    deletion_pending_until = excluded.deletion_pending_until
                """,
                (user_id, encrypted_user_key, status, now, deletion_pending_until),
            )

    def update_user_key_status(self, user_id: str, status: str, deletion_pending_until: str | None) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE user_keys SET status = ?, deletion_pending_until = ? WHERE user_id = ?",
                (status, deletion_pending_until, user_id),
            )

    def add_audit_event(self, event: dict[str, Any]) -> None:
        payload = event.get("payload_json", {})
        if not isinstance(payload, str):
            payload = json.dumps(payload, ensure_ascii=True, sort_keys=True)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_events (
                    id, event_type, project_id, user_id, media_id, actor, payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["id"],
                    event["event_type"],
                    event["project_id"],
                    event.get("user_id"),
                    event.get("media_id"),
                    event.get("actor", "system"),
                    payload,
                    event.get("created_at", utcnow_iso()),
                ),
            )

    def list_audit_events_for_user(self, user_id: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_events WHERE user_id = ? ORDER BY created_at", (user_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def add_review_item(self, item: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO review_items (
                    id, media_id, status, risk_score, review_payload_ref, admin_decision,
                    admin_note, created_at, decided_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["id"],
                    item["media_id"],
                    item["status"],
                    item["risk_score"],
                    item.get("review_payload_ref"),
                    item.get("admin_decision"),
                    item.get("admin_note"),
                    item.get("created_at", utcnow_iso()),
                    item.get("decided_at"),
                ),
            )

    def list_review_queue(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT review_items.*, media_items.flow_id, media_items.user_id
                FROM review_items
                JOIN media_items ON media_items.id = review_items.media_id
                WHERE review_items.status = 'awaiting_review'
                ORDER BY review_items.created_at
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def decide_review(self, media_id: str, status: str, admin_decision: str, admin_note: str | None) -> None:
        now = utcnow_iso()
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE review_items
                SET status = ?, admin_decision = ?, admin_note = ?, decided_at = ?
                WHERE media_id = ? AND status = 'awaiting_review'
                """,
                (status, admin_decision, admin_note, now, media_id),
            )

    def mark_user_deletion_pending(self, user_id: str, pending_until: str) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE media_items
                SET status = 'deleted_pending', deletion_pending_until = ?, updated_at = ?
                WHERE user_id = ? AND status != 'deleted'
                """,
                (pending_until, utcnow_iso(), user_id),
            )
            conn.execute(
                "UPDATE user_keys SET status = 'deletion_pending', deletion_pending_until = ? WHERE user_id = ?",
                (pending_until, user_id),
            )

    def restore_user_deletion_pending(self, user_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE media_items
                SET status = 'approved', deletion_pending_until = NULL, updated_at = ?
                WHERE user_id = ? AND status = 'deleted_pending'
                """,
                (utcnow_iso(), user_id),
            )
            conn.execute(
                "UPDATE user_keys SET status = 'active', deletion_pending_until = NULL WHERE user_id = ?",
                (user_id,),
            )

    def finalize_user_deletion(self, user_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE media_items SET status = 'deleted', deleted_at = ?, updated_at = ? WHERE user_id = ?",
                (utcnow_iso(), utcnow_iso(), user_id),
            )
            conn.execute(
                "UPDATE user_keys SET status = 'deleted', encrypted_user_key = '', deletion_pending_until = NULL WHERE user_id = ?",
                (user_id,),
            )
