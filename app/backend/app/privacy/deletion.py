"""PRIV-1 — "Delete my account", with a 7-day grace period.

Request   the learner types DELETE. The account is disabled at once: banned in
          Supabase auth (which blocks token refresh), every session signed out,
          and ``app_metadata.deletion_scheduled_at`` set so the API gate in
          ``app.core.auth`` refuses any still-valid access token.
Cancel    within 7 days, restores the account in full: nothing was removed.
Erase     after 7 days ``erase_due_accounts`` walks ``user_data_registry`` —
          deletes the learner's own rows, removes the user link from community
          content and financial records, deletes the profile and then the auth
          user.

The job is driven by ``account_deletion_log``, not ``profiles``, so a run that
fails after the profile row is gone is still retried. Every step is safe to
re-run: a second pass finds nothing and counts zero.

Nothing here logs a name, phone number or email: user id, timestamps, counts.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app.analytics.events import record as record_event
from app.privacy import store
from app.privacy.export import _parse_ts
from app.privacy.user_data_registry import (
    ANONYMISE,
    DELETE,
    WRITING_RPC,
    Child,
    Entry,
    erasure_order,
)

logger = logging.getLogger(__name__)

CONFIRM_TEXT = "DELETE"
GRACE = timedelta(days=7)
REAUTH_WINDOW = timedelta(minutes=15)
#: GoTrue has no "forever"; 100 years is its idiom for a standing ban.
BAN_FOREVER = "876000h"
BAN_NONE = "none"
META_KEY = "deletion_scheduled_at"
LOG = "account_deletion_log"
MAX_PER_RUN = 200
STAFF_ROLES = frozenset({"admin", "super_admin"})


class DeletionError(Exception):
    """A request that cannot proceed. ``status`` is the HTTP status."""

    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


# ---------------------------------------------------------------------------
# Auth admin
# ---------------------------------------------------------------------------

def _admin(sb: Any) -> Any:
    admin = getattr(getattr(sb, "auth", None), "admin", None)
    if admin is None:
        raise DeletionError("auth_unavailable", "Account service is unavailable. Try again shortly.", 503)
    return admin


def _set_ban(sb: Any, user_id: str, *, banned: bool, scheduled_for: datetime | None = None) -> None:
    attributes: dict[str, Any] = {"ban_duration": BAN_FOREVER if banned else BAN_NONE}
    if banned and scheduled_for is not None:
        attributes["app_metadata"] = {META_KEY: scheduled_for.isoformat()}
    _admin(sb).update_user_by_id(user_id, attributes)


def _clear_marker(sb: Any, user_id: str) -> None:
    # GoTrue merges app_metadata and drops a key set to null.
    _admin(sb).update_user_by_id(user_id, {"ban_duration": BAN_NONE, "app_metadata": {META_KEY: None}})


def _sign_out_everywhere(sb: Any, token: str | None) -> None:
    if not token:
        return
    try:
        _admin(sb).sign_out(token, "global")
    except Exception as exc:  # noqa: BLE001 — the ban already blocks refresh
        logger.warning("privacy.sign_out_failed error=%s", type(exc).__name__)


def _invalidate(token: str | None) -> None:
    if not token:
        return
    from app.core.auth import invalidate_token

    invalidate_token(token)


# ---------------------------------------------------------------------------
# Log rows
# ---------------------------------------------------------------------------

def _open_rows(sb: Any) -> list[dict[str, Any]]:
    return (
        sb.table(LOG).select("*").is_("cancelled_at", None).is_("erased_at", None).limit(1000).execute().data
        or []
    )


def open_request(sb: Any, user_id: str) -> dict[str, Any] | None:
    rows = (
        sb.table(LOG)
        .select("*")
        .eq("user_id", user_id)
        .is_("cancelled_at", None)
        .is_("erased_at", None)
        .limit(1)
        .execute()
        .data
        or []
    )
    return rows[0] if rows else None


def _is_staff(sb: Any, user: dict[str, Any]) -> bool:
    if user.get("role") in STAFF_ROLES:
        return True
    rows = (
        sb.table("profiles").select("is_admin,is_instructor,is_mentor").eq("id", user["id"]).limit(1).execute().data
        or []
    )
    row = rows[0] if rows else {}
    return bool(row.get("is_admin") or row.get("is_instructor") or row.get("is_mentor"))


def _pro(user_id: str) -> dict[str, Any]:
    try:
        from app.payments.entitlement import get_entitlement

        ent = get_entitlement(user_id) or {}
    except Exception:  # noqa: BLE001 — the warning is advisory
        ent = {}
    return {
        "active_pro": ent.get("tier") == "pro" and ent.get("plan_code") != "trial" and not ent.get("is_trial"),
        "pro_period_end": ent.get("period_end") if ent.get("tier") == "pro" else None,
    }


def status(sb: Any, user: dict[str, Any]) -> dict[str, Any]:
    row = open_request(sb, user["id"])
    return {
        "scheduled": row is not None,
        "requested_at": (row or {}).get("requested_at"),
        "scheduled_for": (row or {}).get("scheduled_for"),
        "grace_days": GRACE.days,
        **_pro(user["id"]),
    }


# ---------------------------------------------------------------------------
# Request / cancel
# ---------------------------------------------------------------------------

def request_deletion(sb: Any, user: dict[str, Any], token: str | None, confirm: str, now: datetime) -> dict[str, Any]:
    if (confirm or "").strip() != CONFIRM_TEXT:
        raise DeletionError("confirmation_required", f"Type {CONFIRM_TEXT} to confirm.", 400)
    if user.get("is_anonymous"):
        raise DeletionError("anonymous_account", "Guest sessions are removed automatically.", 409)
    if _is_staff(sb, user):
        raise DeletionError(
            "staff_account",
            "Staff, instructor and mentor accounts can't be deleted here. Contact support.",
            409,
        )
    user_id = user["id"]
    existing = open_request(sb, user_id)
    if existing:
        return status(sb, user)

    scheduled_for = now + GRACE
    inserted = (
        sb.table(LOG)
        .insert(
            {
                "user_id": user_id,
                "requested_at": now.isoformat(),
                "scheduled_for": scheduled_for.isoformat(),
                "counts": {},
            }
        )
        .execute()
        .data
        or []
    )
    sb.table("profiles").update({"deletion_scheduled_at": scheduled_for.isoformat()}).eq("id", user_id).execute()
    try:
        _set_ban(sb, user_id, banned=True, scheduled_for=scheduled_for)
    except Exception as exc:  # noqa: BLE001
        # The account could not be disabled, so the request did not happen.
        sb.table("profiles").update({"deletion_scheduled_at": None}).eq("id", user_id).execute()
        if inserted:
            sb.table(LOG).update({"cancelled_at": now.isoformat()}).eq("id", inserted[0]["id"]).execute()
        logger.error("privacy.delete_request_failed user=%s error=%s", user_id, type(exc).__name__)
        if isinstance(exc, DeletionError):
            raise
        raise DeletionError("auth_unavailable", "We couldn't schedule the deletion. Try again shortly.", 503) from exc

    _sign_out_everywhere(sb, token)
    _invalidate(token)
    logger.info("privacy.delete_requested user=%s scheduled_for=%s", user_id, scheduled_for.isoformat())
    record_event(sb, user_id, "account_deletion_requested")
    return {
        "scheduled": True,
        "requested_at": now.isoformat(),
        "scheduled_for": scheduled_for.isoformat(),
        "grace_days": GRACE.days,
        **_pro(user_id),
    }


def cancel_deletion(sb: Any, user: dict[str, Any], token: str | None, now: datetime) -> dict[str, Any]:
    user_id = user["id"]
    row = open_request(sb, user_id)
    if not row:
        raise DeletionError("nothing_to_cancel", "This account is not scheduled for deletion.", 409)
    if row.get("last_attempt_at"):
        raise DeletionError("erasure_started", "Deletion has already started and can't be cancelled.", 409)
    try:
        _clear_marker(sb, user_id)
    except Exception as exc:  # noqa: BLE001
        logger.error("privacy.delete_cancel_failed user=%s error=%s", user_id, type(exc).__name__)
        if isinstance(exc, DeletionError):
            raise
        raise DeletionError("auth_unavailable", "We couldn't cancel the deletion. Try again shortly.", 503) from exc
    sb.table("profiles").update({"deletion_scheduled_at": None}).eq("id", user_id).execute()
    sb.table(LOG).update({"cancelled_at": now.isoformat(), "reauth_until": None}).eq("id", row["id"]).execute()
    _invalidate(token)
    logger.info("privacy.delete_cancelled user=%s", user_id)
    return {"scheduled": False, "requested_at": None, "scheduled_for": None, "grace_days": GRACE.days, **_pro(user_id)}


# ---------------------------------------------------------------------------
# Signing in to cancel
# ---------------------------------------------------------------------------

def _digits(value: Any) -> str:
    return "".join(ch for ch in str(value or "") if ch.isdigit())


def _matches(auth_user: Any, phone: str | None, email: str | None) -> bool:
    user = getattr(auth_user, "user", auth_user)
    if phone and _digits(phone) and _digits(getattr(user, "phone", None)) == _digits(phone):
        return True
    have = str(getattr(user, "email", None) or "").strip().lower()
    return bool(email and have and have == email.strip().lower())


def open_reauth_window(sb: Any, phone: str | None, email: str | None, now: datetime) -> bool:
    """Lift the ban for 15 minutes on a pending-deletion account that signs in
    with this phone or email, so its owner can verify (OTP or Google) and reach
    the Cancel screen. The API gate still refuses everything else.

    Looks the account up through the auth admin API among open requests only,
    so no phone or email has to be stored for it. The caller always gets the
    same answer whether or not anything matched.
    """
    if not (phone or email):
        return False
    admin = _admin(sb)
    for row in _open_rows(sb):
        due = _parse_ts(row.get("scheduled_for"))
        if due is None or due <= now or row.get("last_attempt_at"):
            continue
        try:
            found = admin.get_user_by_id(row["user_id"])
        except Exception:  # noqa: BLE001
            continue
        if not _matches(found, phone, email):
            continue
        admin.update_user_by_id(row["user_id"], {"ban_duration": BAN_NONE})
        sb.table(LOG).update({"reauth_until": (now + REAUTH_WINDOW).isoformat()}).eq("id", row["id"]).execute()
        logger.info("privacy.reauth_window_opened user=%s", row["user_id"])
        return True
    return False


def relock(sb: Any, user: dict[str, Any], token: str | None) -> None:
    """The learner looked at the Cancel screen and chose to keep the deletion."""
    row = open_request(sb, user["id"])
    if not row:
        return
    _admin(sb).update_user_by_id(user["id"], {"ban_duration": BAN_FOREVER})
    sb.table(LOG).update({"reauth_until": None}).eq("id", row["id"]).execute()
    _sign_out_everywhere(sb, token)
    _invalidate(token)


def relock_lapsed_windows(sb: Any, now: datetime | None = None) -> dict[str, Any]:
    """Re-ban accounts whose 15-minute sign-in window ran out unused."""
    now = now or datetime.now(timezone.utc)
    relocked = 0
    for row in _open_rows(sb):
        until = _parse_ts(row.get("reauth_until"))
        if until is None or until > now:
            continue
        try:
            _admin(sb).update_user_by_id(row["user_id"], {"ban_duration": BAN_FOREVER})
        except Exception as exc:  # noqa: BLE001
            logger.warning("privacy.relock_failed user=%s error=%s", row["user_id"], type(exc).__name__)
            continue
        sb.table(LOG).update({"reauth_until": None}).eq("id", row["id"]).execute()
        relocked += 1
    return {"relocked": relocked}


# ---------------------------------------------------------------------------
# Erasure
# ---------------------------------------------------------------------------

def _count(result: Any) -> int:
    return len(getattr(result, "data", None) or [])


def _remove_files(sb: Any, child: Child, rows: list[dict[str, Any]]) -> int:
    if not child.storage:
        return 0
    bucket_col, path_col = child.storage
    by_bucket: dict[str, list[str]] = {}
    for row in rows:
        if row.get(bucket_col) and row.get(path_col):
            by_bucket.setdefault(row[bucket_col], []).append(row[path_col])
    removed = 0
    for bucket, paths in by_bucket.items():
        for batch in store.chunks(paths):
            sb.storage.from_(bucket).remove(batch)
            removed += len(batch)
    return removed


def _erase_children(sb: Any, children: tuple[Child, ...], parent_ids: list[Any], counts: dict[str, int]) -> None:
    for child in children:
        if not parent_ids:
            continue
        rows = store.fetch_in(sb, child.table, child.fk, parent_ids)
        if rows is None:
            continue
        if child.children:
            _erase_children(sb, child.children, [r.get("id") for r in rows if r.get("id")], counts)
        if child.storage:
            counts[f"{child.table}:files"] = counts.get(f"{child.table}:files", 0) + _remove_files(sb, child, rows)
        deleted = 0
        for batch in store.chunks(parent_ids):
            deleted += _count(sb.table(child.table).delete().in_(child.fk, batch).execute())
        counts[child.table] = counts.get(child.table, 0) + deleted


def _erase_entry(sb: Any, entry: Entry, user_id: str, counts: dict[str, int]) -> None:
    total = 0
    present = False
    for column in entry.columns:
        try:
            if entry.policy == ANONYMISE:
                patch = {column: None, **dict(entry.scrub)}
                total += _count(sb.table(entry.table).update(patch).eq(column, user_id).execute())
            else:
                if entry.children:
                    parents = store.fetch_eq(sb, entry.table, column, user_id)
                    if parents is None:
                        continue
                    _erase_children(sb, entry.children, [r.get("id") for r in parents if r.get("id")], counts)
                total += _count(sb.table(entry.table).delete().eq(column, user_id).execute())
            present = True
        except Exception as exc:  # noqa: BLE001
            if store.is_absent(exc):
                continue
            raise
    if present:
        counts[entry.table] = total


def _erase_writing_history(sb: Any, user_id: str, counts: dict[str, int]) -> None:
    try:
        data = sb.rpc(WRITING_RPC, {"p_user": user_id}).execute().data
    except Exception as exc:  # noqa: BLE001
        text = str(exc).lower()
        if "pgrst202" in text or "could not find the function" in text:
            return
        raise
    if isinstance(data, dict):
        for table, n in data.items():
            counts[table] = int(n or 0)


def _delete_auth_user(sb: Any, user_id: str) -> bool:
    """Same call as ``app.profile.anonymous_cleanup``. True when the auth user
    is gone — including when it was already gone on an earlier run."""
    try:
        _admin(sb).delete_user(user_id)
        return True
    except DeletionError:
        raise
    except Exception as exc:  # noqa: BLE001
        text = str(exc).lower()
        if "not found" in text or "user_not_found" in text or "404" in text:
            return False
        raise


def erase_account(sb: Any, user_id: str) -> dict[str, int]:
    """Erase one account. Raises on any failure; safe to call again."""
    counts: dict[str, int] = {}
    _erase_writing_history(sb, user_id, counts)
    for entry in erasure_order():
        if entry.policy not in (DELETE, ANONYMISE) or entry.erase_via:
            continue
        _erase_entry(sb, entry, user_id, counts)
    counts["auth_user"] = 1 if _delete_auth_user(sb, user_id) else 0
    try:
        from app.payments.entitlement import invalidate

        invalidate(user_id)
    except Exception:  # noqa: BLE001
        pass
    return counts


def erase_due_accounts(sb: Any, now: datetime | None = None) -> dict[str, Any]:
    """Daily job: erase every account whose 7 days have passed."""
    now = now or datetime.now(timezone.utc)
    due = [
        row
        for row in _open_rows(sb)
        if (_parse_ts(row.get("scheduled_for")) or now + GRACE) <= now
    ][:MAX_PER_RUN]
    erased = failed = 0
    for row in due:
        user_id = row["user_id"]
        sb.table(LOG).update({"last_attempt_at": now.isoformat()}).eq("id", row["id"]).execute()
        try:
            counts = erase_account(sb, user_id)
        except Exception as exc:  # noqa: BLE001 — retried on the next run
            failed += 1
            logger.error("privacy.erase_failed user=%s error=%s", user_id, type(exc).__name__)
            continue
        sb.table(LOG).update({"erased_at": now.isoformat(), "counts": counts}).eq("id", row["id"]).execute()
        erased += 1
        logger.info("privacy.erased user=%s rows=%s", user_id, sum(counts.values()))
    relocked = relock_lapsed_windows(sb, now)["relocked"]
    return {"due": len(due), "erased": erased, "failed": failed, "relocked": relocked}
