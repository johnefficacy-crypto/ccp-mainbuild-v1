"""CI-XDIST-1: which test modules reach the shared CI Postgres, and the checks
that keep that list explicit.

The backend job runs ``pytest -n auto --dist loadgroup``. Modules that reach
the Postgres service share two databases (``EWP_PG_DSN``, ``SNAP_LOCK_PG_DSN``)
and must run on one xdist worker. A module opts in with::

    pytestmark = pytest.mark.shared_postgres

``tests/conftest.py`` turns that marker into the xdist group. Nothing here
decides the grouping; this module only detects a module that looks like it
reaches the database, so a missing marker fails loudly (at collection, in
``tests/test_ci_xdist_grouping.py``, and in the shared ``_psql`` helpers)
instead of flaking.
"""
from __future__ import annotations

import ast
from functools import lru_cache
from pathlib import Path

import pytest

MARKER = "shared_postgres"
FIX = "add `pytestmark = pytest.mark.shared_postgres` (or add it to the module's pytestmark list)"

BACKEND_ROOT = Path(__file__).resolve().parents[1]
DSN_ENV = ("EWP_PG_DSN", "SNAP_LOCK_PG_DSN")
PG_DRIVERS = frozenset({"psycopg", "psycopg2", "asyncpg"})

# This package's own machinery names the DSNs and drivers without using them.
_EXEMPT = frozenset({"_shared_postgres.py", "conftest.py", "test_ci_xdist_grouping.py"})


class _Module:
    """What one test file says about itself, read from its AST (never imported)."""

    def __init__(self, path: Path) -> None:
        self.direct: list[str] = []          # evidence found in this file
        self.imports: dict[str, Path] = {}   # local name -> imported tests/ file
        self.marked = False                  # pytestmark names shared_postgres
        self.mark_alias: str | None = None   # pytestmark = <alias>.pytestmark
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            return
        if path.name in _EXEMPT:
            return
        # Bare string statements (docstrings) are prose, not code.
        prose = {
            id(node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        }
        seen: set[str] = set()

        def note(reason: str, lineno: int) -> None:
            if reason not in seen:
                seen.add(reason)
                self.direct.append(f"{reason} (line {lineno})")

        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if id(node) in prose:
                    continue
                for name in DSN_ENV:
                    if name in node.value:
                        note(f"references {name}", node.lineno)
                if node.value == "psql":
                    note("runs psql", node.lineno)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in PG_DRIVERS:
                        note(f"imports {top}", node.lineno)
                    self._local(alias.asname or top, alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                top = node.module.split(".")[0]
                if top in PG_DRIVERS:
                    note(f"imports {top}", node.lineno)
                self._local(None, node.module)
                for alias in node.names:
                    self._local(alias.asname or alias.name, f"{node.module}.{alias.name}")

        for stmt in tree.body:
            if not (isinstance(stmt, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "pytestmark" for t in stmt.targets
            )):
                continue
            value = stmt.value
            self.marked = any(
                isinstance(n, ast.Attribute) and n.attr == MARKER for n in ast.walk(value)
            )
            if (isinstance(value, ast.Attribute) and value.attr == "pytestmark"
                    and isinstance(value.value, ast.Name)):
                self.mark_alias = value.value.id

    def _local(self, name: str | None, dotted: str) -> None:
        if dotted.split(".")[0] != "tests":
            return
        target = BACKEND_ROOT.joinpath(*dotted.split(".")).with_suffix(".py")
        if target.is_file():
            self.imports[name or dotted] = target


@lru_cache(maxsize=None)
def _module(path: Path) -> _Module:
    return _Module(path)


def evidence(path, _stack: frozenset = frozenset()) -> list[str]:
    """Reasons ``path`` looks like it reaches the shared Postgres ([] = none).

    Direct: a DSN name or ``"psql"`` in code (docstrings and comments do not
    count), or an import of a real Postgres driver. Indirect: an import from
    another tests/ module that itself has evidence — the route a shared helper
    or fixture takes.
    """
    path = Path(path).resolve()
    info = _module(path)
    reasons = list(info.direct)
    for target in dict.fromkeys(info.imports.values()):
        if target != path and target not in _stack and evidence(target, _stack | {path}):
            reasons.append(f"imports helpers from {target.relative_to(BACKEND_ROOT).as_posix()}")
    return reasons


def has_marker(path, _stack: frozenset = frozenset()) -> bool:
    """True when the module's ``pytestmark`` carries ``shared_postgres``, either
    written out or taken whole from a marked module (``pytestmark = base.pytestmark``)."""
    path = Path(path).resolve()
    info = _module(path)
    if info.marked:
        return True
    target = info.imports.get(info.mark_alias) if info.mark_alias else None
    return bool(target and target not in _stack and has_marker(target, _stack | {path}))


def unmarked_message(path, reasons: list[str]) -> str:
    try:
        shown = Path(path).resolve().relative_to(BACKEND_ROOT).as_posix()
    except ValueError:
        shown = str(path)
    return (
        f"{shown} reaches the shared CI Postgres ({'; '.join(reasons)}) but is not marked "
        f"shared_postgres, so under xdist it would run in parallel with the other "
        f"database modules. Fix: {FIX}."
    )


# --- runtime guard for the shared database helpers ---------------------------

_current_item = None


def set_current_item(item) -> None:
    global _current_item
    _current_item = item


def require_shared_postgres(helper: str) -> None:
    """Called by the cross-module ``_psql`` helpers before they touch Postgres:
    fail fast when the running test's module is not marked ``shared_postgres``."""
    item = _current_item
    if item is not None and item.get_closest_marker(MARKER) is None:
        pytest.fail(
            f"{helper} was called from {item.nodeid}, whose module is not marked "
            f"shared_postgres. Fix: {FIX}.",
            pytrace=False,
        )
