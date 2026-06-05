from __future__ import annotations

import base64
import hashlib
import json
import os

from cryptography.fernet import Fernet


class KeyManager:
    def __init__(self, master_key_env: str = "AEGISMEDIA_MASTER_KEY") -> None:
        self.master_key_env = master_key_env
        self.master_fernet = Fernet(self._load_master_key())

    def _load_master_key(self) -> bytes:
        configured = os.getenv(self.master_key_env)
        if configured:
            try:
                Fernet(configured.encode("utf-8"))
                return configured.encode("utf-8")
            except Exception:
                digest = hashlib.sha256(configured.encode("utf-8")).digest()
                return base64.urlsafe_b64encode(digest)
        digest = hashlib.sha256(b"aegismedia-dev-insecure-master-key").digest()
        return base64.urlsafe_b64encode(digest)

    def encrypt_master(self, value: bytes) -> str:
        return self.master_fernet.encrypt(value).decode("utf-8")

    def decrypt_master(self, token: str) -> bytes:
        return self.master_fernet.decrypt(token.encode("utf-8"))

    def get_or_create_user_fernet(self, db: object, user_id: str) -> Fernet:
        row = db.get_user_key(user_id)
        if row and row.get("encrypted_user_key"):
            raw_key = self.decrypt_master(row["encrypted_user_key"])
            return Fernet(raw_key)
        raw_key = Fernet.generate_key()
        db.upsert_user_key(user_id, self.encrypt_master(raw_key), status="active")
        return Fernet(raw_key)

    def encrypt_json_for_user(self, db: object, user_id: str, payload: object) -> str:
        user_fernet = self.get_or_create_user_fernet(db, user_id)
        raw = json.dumps(payload, ensure_ascii=True, sort_keys=True, default=str).encode("utf-8")
        return user_fernet.encrypt(raw).decode("utf-8")

    def decrypt_json_for_user(self, db: object, user_id: str, token: str) -> object:
        row = db.get_user_key(user_id)
        if not row or not row.get("encrypted_user_key"):
            return {"error": "user_key_unavailable_or_crypto_shredded"}
        user_fernet = Fernet(self.decrypt_master(row["encrypted_user_key"]))
        raw = user_fernet.decrypt(token.encode("utf-8")).decode("utf-8")
        return json.loads(raw)
