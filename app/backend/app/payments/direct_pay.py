"""LIST-1 — "Pay the seller directly" listings.

Career Copilot never collects money for third parties (Option A, locked
2026-12-19). A paid note, mentor lecture or marketplace product instead carries
the seller's own payment link; the buyer pays the seller directly.

All three listing types live on ``public.courses`` (migration 352):
``listing_type`` (notes | mentor_lecture | product), ``seller_name`` and
``seller_payment_url``. Only admins set them, through FastAPI on the service
role; migration 352's trigger keeps them out of reach of direct client writes.

``SELLER_URL_RE`` is the same rule as the ``courses_seller_payment_url_check``
constraint: ``https://<non-space>`` or ``upi://pay?<non-space>``, nothing else.
"""
from __future__ import annotations

import re
from typing import Any

from fastapi import HTTPException

LISTING_TYPES = ("notes", "mentor_lecture", "product")
LISTING_TABLES = ("courses",)
SELLER_URL_MAX = 2048
SELLER_NAME_MAX = 120
SELLER_URL_RE = re.compile(r"^(https://\S+|upi://pay\?\S+)$")

# PostgREST select fragment for the listing columns. Kept separate so a read
# can retry without it while migration 352 is not yet applied.
LISTING_COLUMNS = "listing_type, seller_name, seller_payment_url"

SELLER_RIGHTS_CONFIRMATION = "Seller confirmed they own or are licensed to sell this content"


def is_valid_seller_url(url: str | None) -> bool:
    return (
        isinstance(url, str)
        and len(url) <= SELLER_URL_MAX
        and bool(SELLER_URL_RE.match(url))
    )


def normalise_listing_fields(fields: dict[str, Any]) -> dict[str, Any]:
    """Validate the LIST-1 keys present in ``fields`` and return them cleaned.

    ``""`` (after strip) means "clear" and becomes ``None``. Raises 422 with a
    machine-readable ``code`` on a bad value.
    """
    out: dict[str, Any] = {}
    if "listing_type" in fields:
        value = (fields["listing_type"] or "").strip() or None
        if value is not None and value not in LISTING_TYPES:
            raise HTTPException(
                status_code=422,
                detail={"code": "invalid_listing_type", "allowed": list(LISTING_TYPES)},
            )
        out["listing_type"] = value
    if "seller_name" in fields:
        value = (fields["seller_name"] or "").strip() or None
        if value is not None and len(value) > SELLER_NAME_MAX:
            raise HTTPException(status_code=422, detail={"code": "invalid_seller_name"})
        out["seller_name"] = value
    if "seller_payment_url" in fields:
        value = (fields["seller_payment_url"] or "").strip() or None
        if value is not None and not is_valid_seller_url(value):
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "invalid_seller_payment_url",
                    "message": "Seller payment link must start with https:// or upi://pay?",
                },
            )
        out["seller_payment_url"] = value
    return out


def listing_fields(row: dict[str, Any]) -> dict[str, Any]:
    """The learner-facing LIST-1 fields of a ``courses`` row."""
    return {
        "listing_type": row.get("listing_type"),
        "seller_name": row.get("seller_name"),
        "seller_payment_url": row.get("seller_payment_url"),
    }
