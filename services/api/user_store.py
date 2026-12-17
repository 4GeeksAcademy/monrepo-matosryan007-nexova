from __future__ import annotations

import hashlib
import os
import secrets
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tinydb import Query, TinyDB

from auth import hash_password
from storage import open_tinydb


RESET_TOKEN_MINUTES = int(os.getenv("RESET_TOKEN_EXPIRE_MINUTES", "15"))


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class UserStore:
    def __init__(self, db: TinyDB):
        self.db = db
        self.users = db.table("users")
        self.profiles = db.table("profiles")
        self.resets = db.table("password_resets")
        self.lock = threading.Lock()

    @classmethod
    def open(cls):
        path = os.getenv("AUTH_DB_PATH", str(Path(__file__).parent / "data" / "auth.json"))
        return cls(open_tinydb(path, "auth"))

    @classmethod
    def from_request(cls, request):
        return request.app.state.user_store

    def close(self):
        self.db.close()

    @staticmethod
    def _public(doc):
        return {"id": doc.doc_id, "email": doc["email"], "is_active": doc["is_active"], "role": doc["role"], "created_at": doc["created_at"]}

    @classmethod
    def _with_secrets(cls, doc):
        # token_version: bumped on every password change; JWTs carry it, so older ones stop working.
        return {**cls._public(doc), "hassed_password": doc["hassed_password"], "token_version": doc.get("token_version", 0),
                "uuid": doc.get("uuid")}

    def create_user(self, body):
        with self.lock:
            email = str(body.email).lower()
            if self.users.search(Query().email == email):
                return None
            user_id = self.users.insert({
                "email": email,
                "hassed_password": hash_password(body.password),
                "is_active": body.is_active,
                "role": body.role,
                "uuid": str(uuid.uuid4()),  # stable id other databases (inventory) can reference
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
            fields = {k: v for k, v in body.model_dump().items() if k in {"name", "phone", "address"}}
            self.profiles.insert({"user_id": user_id, **fields})
            return self.get_user(user_id)

    def get_user(self, user_id: int):
        doc = self.users.get(doc_id=user_id)
        return self._public(doc) if doc else None

    def get_auth_user(self, user_id: int):
        doc = self.users.get(doc_id=user_id)
        if doc and not doc.get("uuid"):
            # Accounts created before the uuid existed get theirs the first time they sign in.
            with self.lock:
                self.users.update({"uuid": str(uuid.uuid4())}, doc_ids=[user_id])
                doc = self.users.get(doc_id=user_id)
        return self._with_secrets(doc) if doc else None

    def get_by_email(self, email: str):
        doc = self.users.get(Query().email == email.lower())
        return self._with_secrets(doc) if doc else None

    def list_users(self):
        return [self._public(doc) for doc in self.users.all()]

    def update_user(self, user_id: int, body):
        doc = self.users.get(doc_id=user_id)
        if not doc:
            return None
        updates = body.model_dump(exclude_unset=True, exclude_none=True)
        if "email" in updates:
            updates["email"] = str(updates["email"]).lower()
        if "password" in updates:
            updates["hassed_password"] = hash_password(updates.pop("password"))
        self.users.update(updates, doc_ids=[user_id])
        return self._public(self.users.get(doc_id=user_id))

    def delete_user(self, user_id: int):
        if not self.users.contains(doc_id=user_id):
            return False
        self.users.remove(doc_ids=[user_id])
        self.profiles.remove(Query().user_id == user_id)
        return True

    def get_profile(self, user_id: int):
        doc = self.profiles.get(Query().user_id == user_id)
        return {"id": doc.doc_id, **doc} if doc else None

    def save_profile(self, user_id: int, data: dict):
        existing = self.profiles.get(Query().user_id == user_id)
        if existing:
            self.profiles.update(data, doc_ids=[existing.doc_id])
        else:
            self.profiles.insert({"user_id": user_id, **data})
        return self.get_profile(user_id)

    # ---- password reset ----
    def create_reset_token(self, user_id: int) -> str:
        """Return a new single-use token. Only its SHA-256 hash is stored, so a leaked DB file does not
        leak usable links. Any earlier unused token of the same user is revoked."""
        token = secrets.token_urlsafe(32)
        with self.lock:
            self.resets.remove(Query().user_id == user_id)
            self.resets.insert({
                "user_id": user_id,
                "token_hash": _token_hash(token),
                "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=RESET_TOKEN_MINUTES)).isoformat(),
            })
        return token

    def consume_reset_token(self, token: str):
        """Return the user id if the token is valid and unexpired, and delete it (single use)."""
        with self.lock:
            doc = self.resets.get(Query().token_hash == _token_hash(token))
            if not doc:
                return None
            self.resets.remove(doc_ids=[doc.doc_id])
            if datetime.fromisoformat(doc["expires_at"]) < datetime.now(timezone.utc):
                return None
            return doc["user_id"]

    def set_password(self, user_id: int, new_password: str) -> int | None:
        """Store the new password and return the new token version (all earlier tokens become invalid).
        None if the user no longer exists (e.g. deleted after a reset token was issued)."""
        with self.lock:
            doc = self.users.get(doc_id=user_id)
            if doc is None:
                return None
            version = doc.get("token_version", 0) + 1
            self.users.update({"hassed_password": hash_password(new_password), "token_version": version}, doc_ids=[user_id])
            self.resets.remove(Query().user_id == user_id)
        return version
