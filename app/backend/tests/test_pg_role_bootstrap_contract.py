"""MAIN-FIX-1 regression guard: Postgres roles are cluster-wide.

Every Postgres-backed suite in CI shares one server, so a suite that creates
``service_role`` without ``BYPASSRLS`` leaks a wrongly shaped role into every
later suite, whose ``CREATE ROLE ... EXCEPTION WHEN duplicate_object`` then
keeps it. That is how the EI-VC-2 migration test (319) broke
``test_writing_schema_integration::test_effective_view_isolation``: service_role
stopped bypassing RLS and saw 0 rows. Any test that creates ``service_role``
must create it as production has it.
"""
from __future__ import annotations

import re
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
_CREATE = re.compile(r"create\s+role\s+service_role\b([^;]*);", re.IGNORECASE)


def test_every_test_created_service_role_bypasses_rls():
    offenders = []
    for path in sorted(_TESTS.rglob("*.py")):
        if path.name == Path(__file__).name:
            continue
        for match in _CREATE.finditer(path.read_text(encoding="utf-8")):
            if not re.search(r"\bbypassrls\b", match.group(1), re.IGNORECASE):
                offenders.append(f"{path.relative_to(_TESTS)}: CREATE ROLE service_role{match.group(1)}")
    assert not offenders, "service_role must be created WITH BYPASSRLS:\n" + "\n".join(offenders)
