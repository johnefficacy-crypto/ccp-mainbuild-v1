"""CI-XDIST-1 guard: the ``shared_postgres`` marker list stays true.

``tests/conftest.py`` sends every ``shared_postgres`` test to one xdist worker
because those modules share the CI Postgres databases. The marker is written
by hand, so this checks it against what each test file actually does:

  * a module that reaches the database (names ``EWP_PG_DSN`` /
    ``SNAP_LOCK_PG_DSN`` in code, runs ``psql``, imports a Postgres driver, or
    imports helpers from a module that does) must carry the marker — otherwise
    it would run in parallel with the others and fail at random;
  * a module that carries the marker must have such a reason — a stale mark
    quietly drags unrelated tests onto the single database worker.

The scan covers every test file under app/backend, not only the ones selected
for this run.
"""
from __future__ import annotations

import configparser

from tests import _shared_postgres as sp


def _test_modules():
    files = set(sp.BACKEND_ROOT.joinpath("tests").rglob("*.py"))
    files.update(sp.BACKEND_ROOT.joinpath("app").rglob("test_*.py"))
    files.update(sp.BACKEND_ROOT.joinpath("app").rglob("*_test.py"))
    return sorted(p for p in files if "__pycache__" not in p.parts)


def _rel(path) -> str:
    return path.relative_to(sp.BACKEND_ROOT).as_posix()


def test_marker_is_registered():
    ini = configparser.ConfigParser()
    ini.read(sp.BACKEND_ROOT / "pytest.ini", encoding="utf-8")
    names = [line.split(":")[0].strip() for line in ini["pytest"]["markers"].splitlines()]
    assert sp.MARKER in names


def test_every_database_module_is_marked():
    missing = [
        sp.unmarked_message(path, sp.evidence(path))
        for path in _test_modules()
        if sp.evidence(path) and not sp.has_marker(path)
    ]
    assert not missing, "\n".join(missing)


def test_no_stale_shared_postgres_marks():
    stale = [
        _rel(path) for path in _test_modules()
        if sp.has_marker(path) and not sp.evidence(path)
    ]
    assert not stale, (
        "marked shared_postgres but nothing in the module reaches Postgres "
        "(remove the marker): " + ", ".join(stale)
    )


def test_scan_finds_the_database_suite():
    """The two checks above pass vacuously if the detector goes blind."""
    marked = {_rel(p) for p in _test_modules() if sp.has_marker(p)}
    # One per route: DSN + psql, a real driver, a helper import, an inherited pytestmark.
    assert {
        "tests/study_os/test_writing_schema_integration.py",
        "tests/exam_intelligence/test_snapshot_lock_authority_integration.py",
        "tests/test_ipl_6_migration.py",
        "tests/study_os/test_corr_1_migration_integration.py",
    } <= marked


def test_detector_ignores_prose_and_fakes(tmp_path):
    prose = tmp_path / "test_prose.py"
    prose.write_text('"""Pins for the EWP_PG_DSN-gated suite."""\n# psql asyncpg\nX = 1\n', encoding="utf-8")
    fake = tmp_path / "test_fake.py"
    fake.write_text(
        "import sys, types\n"
        "def test_x(monkeypatch):\n"
        "    monkeypatch.setitem(sys.modules, 'asyncpg', types.ModuleType('asyncpg'))\n",
        encoding="utf-8",
    )
    assert sp.evidence(prose) == []
    assert sp.evidence(fake) == []


def test_detector_sees_each_route(tmp_path):
    cases = {
        "env": "import os\nDSN = os.environ.get('SNAP_LOCK_PG_DSN')\n",
        "psql": "import shutil\nP = shutil.which('psql')\n",
        "driver": "def test_x():\n    import psycopg\n",
        "helper": "from tests.test_sec_fix_1d_migration import _psql\n",
    }
    for name, src in cases.items():
        path = tmp_path / f"test_{name}.py"
        path.write_text(src, encoding="utf-8")
        assert sp.evidence(path), name
        assert not sp.has_marker(path), name
