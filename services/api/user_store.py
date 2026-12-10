from __future__ import annotations

import os
import threading
from datetime import datetime, timezone
from pathlib import Path

from tinydb import Query, TinyDB
from tinydb.storages import JSONStorage

from auth import hash_password


class UserStore:
    def __init__(self, db: TinyDB):
        self.db = db
        self.users = db.table("users")
        self.profiles = db.table("profiles")
        self.lock = threading.Lock()

    @classmethod
    def open(cls):
        path = os.getenv("AUTH_DB_PATH", str(Path(__file__).parent / "data" / "auth.json"))
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        return cls(TinyDB(path, storage=JSONStorage))

    @classmethod
    def from_request(cls, request):
        return request.app.state.user_store

    def close(self):
        self.db.close()

    @staticmethod
    def _public(doc):
        return {"id": doc.doc_id, "email": doc["email"], "is_active": doc["is_active"], "role": doc["role"], "created_at": doc["created_at"]}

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
        return {**self._public(doc), "hassed_password": doc["hassed_password"]} if doc else None

    def get_by_email(self, email: str):
        doc = self.users.get(Query().email == email.lower())
        return {**self._public(doc), "hassed_password": doc["hassed_password"]} if doc else None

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
