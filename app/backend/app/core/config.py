import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


class Settings:
    NEXT_PUBLIC_SUPABASE_URL: str = os.getenv("NEXT_PUBLIC_SUPABASE_URL", "")
    NEXT_PUBLIC_SUPABASE_ANON_KEY: str = os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    RAZORPAY_KEY_ID: str = os.getenv("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET: str = os.getenv("RAZORPAY_KEY_SECRET", "")
    NEXT_PUBLIC_RAZORPAY_KEY_ID: str = os.getenv("NEXT_PUBLIC_RAZORPAY_KEY_ID", "")
    RAZORPAY_WEBHOOK_SECRET: str = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")

    # MONEY-1 (D-MONEY = hide, 2026-12-19): every learner payment entry point
    # is refused unless this is exactly "true" (case-insensitive). Unset = off.
    # The Razorpay webhook, refund requests and admin plan routes ignore it.
    PAYMENTS_ENABLED: bool = os.getenv("PAYMENTS_ENABLED", "").lower() == "true"

    # PLAN-GATE-1: the Pro subscription (order, verify) and every free-tier
    # limit are on only when this is exactly "true" (case-insensitive). Unset =
    # off: no limit is enforced and the app behaves as it did before the gate.
    # Marketplace and mentor payments stay on PAYMENTS_ENABLED.
    SUBSCRIPTIONS_ENABLED: bool = os.getenv("SUBSCRIPTIONS_ENABLED", "").lower() == "true"

    # PRO-OFFER-1: secret key for hashing a phone number before it is stored
    # as a free-trial claim (trial_claims.phone_hash). A long random value.
    # Unset = the free trial is not offered. Changing it later would let
    # every phone claim a second trial.
    TRIAL_PHONE_PEPPER: str = os.getenv("TRIAL_PHONE_PEPPER", "")

    # Seller identity printed on payment receipts (an unregistered individual;
    # no GST is charged or shown).
    LEGAL_NAME: str = os.getenv("LEGAL_NAME", "")
    LEGAL_EMAIL: str = os.getenv("LEGAL_EMAIL", "")
    LEGAL_CITY: str = os.getenv("LEGAL_CITY", "")

    # Admin Study OS operations layer is off by default. When enabled,
    # /api/admin/study-os/* routes serve and the AdminShell nav exposes
    # the Study OS section. See docs/engineering/admin-study-os-operations.md.
    ADMIN_STUDY_OS_ENABLED: bool = os.getenv("ADMIN_STUDY_OS_ENABLED", "0").lower() in {"1", "true", "yes", "on"}

    # ELIG-3 (decision ELIG-D13): lets ONE operator verify pack-imported
    # eligibility content whose evidence quotes the server has machine-checked.
    # Off by default: with it off, review is exactly the two-person gate.
    ELIG_SINGLE_OPERATOR_REVIEW: bool = os.getenv("ELIG_SINGLE_OPERATOR_REVIEW", "0").lower() in {"1", "true", "yes", "on"}
    # Directory the manifest / text paths in a pack are relative to, when the
    # stage request does not carry those two files itself. Empty = repo root.
    ELIG_PACK_SOURCES_ROOT: str = os.getenv("ELIG_PACK_SOURCES_ROOT", "")

    # Document Assets (PR1) — Supabase Storage bucket holding personal library
    # uploads. Single-bucket default; admin scopes will route into separate
    # buckets in later PRs. Max upload guard is enforced server-side before a
    # signed upload URL is minted.
    LIBRARY_STORAGE_BUCKET: str = os.getenv("LIBRARY_STORAGE_BUCKET", "library")
    LIBRARY_MAX_UPLOAD_MB: int = int(os.getenv("LIBRARY_MAX_UPLOAD_MB", "25"))
    LIBRARY_DOWNLOAD_URL_TTL_SECONDS: int = int(os.getenv("LIBRARY_DOWNLOAD_URL_TTL_SECONDS", "300"))
    LIBRARY_UPLOAD_URL_TTL_SECONDS: int = int(os.getenv("LIBRARY_UPLOAD_URL_TTL_SECONDS", "300"))
    # PR3: OCR engine selection. `none` (default) means jobs are recorded
    # but auto-finalize to `skipped`. Any other value leaves jobs in
    # `pending` for PR4's engine worker to claim.
    LIBRARY_OCR_ENGINE: str = os.getenv("LIBRARY_OCR_ENGINE", "none")
    # PR3: ceiling for the `/pages` light listing's `limit` query param.
    LIBRARY_PAGES_MAX_LIMIT: int = int(os.getenv("LIBRARY_PAGES_MAX_LIMIT", "500"))

    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


@lru_cache
def get_settings() -> Settings:
    return Settings()