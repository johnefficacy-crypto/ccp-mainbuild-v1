"""Shared fixtures: one row per registry table (and child) for each of two
learners, an auth-admin double, and a Supabase stub that knows the erasure RPC."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from app.privacy.user_data_registry import NOT_PERSONAL, REGISTRY, WRITING_RPC, Child
from tests.persona_questions._stub import SBStub, _RpcCall

U1 = "11111111-1111-1111-1111-111111111111"
U2 = "22222222-2222-2222-2222-222222222222"

WRITING_TABLES = (
    "writing_mastery_outbox", "writing_mastery_shadow", "user_topic_mastery_evidence",
    "writing_sessions",
)


class FakeAuthAdmin:
    def __init__(self, users: dict[str, dict[str, Any]] | None = None):
        self.users = users or {}
        self.calls: list[tuple] = []
        self.fail: set[str] = set()

    def _maybe_fail(self, name: str) -> None:
        if name in self.fail:
            raise RuntimeError(f"{name} unavailable")

    def update_user_by_id(self, user_id, attributes):
        self._maybe_fail("update_user_by_id")
        self.calls.append(("update_user_by_id", user_id, attributes))
        user = self.users.setdefault(user_id, {})
        if "ban_duration" in attributes:
            user["banned"] = attributes["ban_duration"] != "none"
        for key, value in (attributes.get("app_metadata") or {}).items():
            meta = user.setdefault("app_metadata", {})
            if value is None:
                meta.pop(key, None)
            else:
                meta[key] = value

    def sign_out(self, token, scope="global"):
        self.calls.append(("sign_out", token, scope))

    def delete_user(self, user_id):
        self._maybe_fail("delete_user")
        self.calls.append(("delete_user", user_id))
        if user_id not in self.users:
            raise RuntimeError("User not found")
        del self.users[user_id]

    def get_user_by_id(self, user_id):
        user = self.users[user_id]
        return SimpleNamespace(user=SimpleNamespace(id=user_id, phone=user.get("phone"), email=user.get("email")))


class FakeBucket:
    def __init__(self, removed: list):
        self._removed = removed

    def remove(self, paths):
        self._removed.extend(paths)


class PrivacyStub(SBStub):
    def __init__(self, db=None, users=None):
        super().__init__(db)
        self.auth = SimpleNamespace(admin=FakeAuthAdmin(users))
        self.removed_files: list[str] = []
        self.storage = SimpleNamespace(from_=lambda bucket: FakeBucket(self.removed_files))
        self.rpc_calls: list[tuple] = []

    def rpc(self, name, params=None):
        if name == WRITING_RPC:
            self.rpc_calls.append((name, params))
            user = (params or {}).get("p_user")
            counts = {}
            for table in WRITING_TABLES:
                rows = self.db.get(table, [])
                keep = [r for r in rows if r.get("user_id") != user]
                counts[table] = len(rows) - len(keep)
                self.db[table] = keep
            return _RpcCall(counts)
        return super().rpc(name, params)


def _seed_children(db, children: tuple[Child, ...], parent_id: str, tag: str) -> None:
    for child in children:
        row_id = f"{child.table}-{tag}"
        row = {"id": row_id, child.fk: parent_id, "payload": f"{child.table}:{tag}"}
        if child.storage:
            row[child.storage[0]] = "descriptive-pages"
            row[child.storage[1]] = f"{tag}/{row_id}.jpg"
        db.setdefault(child.table, []).append(row)
        _seed_children(db, child.children, row_id, tag)


def seeded_db() -> dict[str, list[dict[str, Any]]]:
    """Every registry table holds rows for U1 and U2 — one per user column."""
    db: dict[str, list[dict[str, Any]]] = {}
    for entry in REGISTRY:
        if entry.policy == NOT_PERSONAL:
            continue
        for tag, uid in (("u1", U1), ("u2", U2)):
            if entry.table == "profiles":
                db.setdefault("profiles", []).append(
                    {"id": uid, "full_name": f"Name {tag}", "phone": f"+9190000000{tag[-1]}",
                     "email": f"{tag}@example.test", "consented_at": "2026-12-19T00:00:00+00:00",
                     "consent_version": "2026-12-19"}
                )
                continue
            for column in entry.columns:
                row_id = f"{entry.table}-{column}-{tag}"
                row = {"id": row_id, column: uid, "payload": f"{entry.table}:{tag}"}
                for extra, _value in entry.scrub:
                    row[extra] = {"contact": f"+9190000000{tag[-1]}"}
                for dropped in entry.export_drop:
                    row[dropped] = f"staff-or-secret-{tag}"
                db.setdefault(entry.table, []).append(row)
                _seed_children(db, entry.children, row_id, f"{column}-{tag}")
    return db


def users() -> dict[str, dict[str, Any]]:
    return {
        U1: {"phone": "919000000001", "email": None},
        U2: {"phone": "919000000002", "email": "u2@example.test"},
    }
