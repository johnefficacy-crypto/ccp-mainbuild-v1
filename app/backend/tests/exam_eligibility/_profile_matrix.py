"""ELIG-TEST-1 — the 54-profile candidate matrix.

gender (male, female, transgender) × category state (UR, EWS, OBC-NCL,
OBC creamy layer, SC, ST) × PwBD (no, yes), with OBC-NCL, SC and ST each split
by "category posts reserved in this stream" (yes / no): 3 × 9 × 2 = 54 rows.

``MATRIX`` is the definition; ``app/backend/tests/fixtures/elig_profile_matrix.csv``
is the committed copy (the test checks the two are identical, row for row).
"""
from __future__ import annotations

import csv
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "elig_profile_matrix.csv"

COLUMNS = (
    "profile_id", "gender", "category_claimed", "obc_ncl_status", "ews_certificate", "pwbd",
    "category_posts_reserved_in_stream", "effective_category", "notes",
)

GENDERS = ("male", "female", "transgender")

#: (code, category_claimed, obc_ncl_status, ews_certificate, posts_reserved, effective_category, notes)
CATEGORY_STATES = (
    ("UR", "UR", "n/a", "n/a", "n/a", "UR", "Unreserved."),
    ("EWS", "EWS", "n/a", "yes", "n/a", "EWS", "EWS with a valid income and asset certificate."),
    ("OBCNCL-R", "OBC", "ncl", "n/a", "yes", "OBC",
     "OBC non-creamy layer; the stream reserves OBC posts."),
    ("OBCNCL-N", "OBC", "ncl", "n/a", "no", "OBC",
     "OBC non-creamy layer; the stream reserves no OBC posts."),
    ("OBCCL", "OBC", "creamy_layer", "n/a", "n/a", "UR",
     "OBC creamy layer: not entitled to OBC reservation, treated as UR."),
    ("SC-R", "SC", "n/a", "n/a", "yes", "SC", "SC; the stream reserves SC posts."),
    ("SC-N", "SC", "n/a", "n/a", "no", "SC", "SC; the stream reserves no SC posts."),
    ("ST-R", "ST", "n/a", "n/a", "yes", "ST", "ST; the stream reserves ST posts."),
    ("ST-N", "ST", "n/a", "n/a", "no", "ST", "ST; the stream reserves no ST posts."),
)


def _matrix() -> list[dict[str, str]]:
    rows = []
    for gender in GENDERS:
        for code, claimed, ncl, ews, reserved, effective, notes in CATEGORY_STATES:
            for pwbd in ("no", "yes"):
                rows.append({
                    "profile_id": f"{gender[0].upper()}-{code}-{'PWD' if pwbd == 'yes' else 'NOPWD'}",
                    "gender": gender, "category_claimed": claimed, "obc_ncl_status": ncl,
                    "ews_certificate": ews, "pwbd": pwbd, "category_posts_reserved_in_stream": reserved,
                    "effective_category": effective,
                    "notes": notes + (" Person with benchmark disability." if pwbd == "yes" else ""),
                })
    return rows


MATRIX: list[dict[str, str]] = _matrix()


def read_csv() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_csv() -> None:
    """Regenerate the fixture: ``python -m tests.exam_eligibility._profile_matrix``."""
    with CSV_PATH.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(MATRIX)


if __name__ == "__main__":
    write_csv()
