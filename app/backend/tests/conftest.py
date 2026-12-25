"""Cross-test setup hooks for the backend test suite."""
from __future__ import annotations

import pytest

from tests import _shared_postgres


@pytest.fixture(autouse=True)
def _reset_per_exam_intelligence_cache():
    """Item 5's per-exam intelligence TTL cache lives at module scope.

    Without an autouse reset, one test populating the cache for
    ``ssc-cgl`` would leak into the next test that uses the same target
    with different seed data. Clear before each test so behaviour is
    deterministic.
    """
    try:
        from app.study_os.mission_control import invalidate_per_exam_intelligence
    except ImportError:
        # Import path not available for tests that don't depend on
        # mission_control (e.g. early-stage modules). Silently skip.
        yield
        return
    invalidate_per_exam_intelligence()
    yield
    invalidate_per_exam_intelligence()


@pytest.fixture(autouse=True)
def _reset_persona_bank_cache():
    """The question-bank TTL cache (cachetools, 10min) lives at module scope.

    Stub Supabase instances differ per test, so a cached row list from
    test A would be served to test B even though B seeded a different
    bank. Clear before and after each test.
    """
    try:
        from app.persona_questions.bank import invalidate_bank_cache
    except ImportError:
        yield
        return
    invalidate_bank_cache()
    yield
    invalidate_bank_cache()


@pytest.fixture(autouse=True)
def _reset_exam_lookup_cache():
    """The exam-lookup TTL cache (cachetools, 10min) lives at module scope."""
    try:
        from app.exam_intelligence.lookup import invalidate_exam_lookup_cache
    except ImportError:
        yield
        return
    invalidate_exam_lookup_cache()
    yield
    invalidate_exam_lookup_cache()


@pytest.fixture(autouse=True)
def _reset_eligibility_rules_cache():
    """The eligibility-rules TTL cache (cachetools, 10min) lives at module scope."""
    try:
        from app.exam_eligibility.evaluator import invalidate_eligibility_rules_cache
    except ImportError:
        yield
        return
    invalidate_eligibility_rules_cache()
    yield
    invalidate_eligibility_rules_cache()


@pytest.fixture(autouse=True)
def _reset_planner_cache():
    """The planner's days-remaining TTL cache lives at module scope."""
    try:
        from app.study_os.planner import invalidate_planner_cache
    except ImportError:
        yield
        return
    invalidate_planner_cache()
    yield
    invalidate_planner_cache()


@pytest.fixture(autouse=True)
def _reset_learner_cache():
    """PERF-1: exam structure and learner evidence are cached per process for 60 s."""
    from app.study_os import learner_cache

    learner_cache.clear()
    yield
    learner_cache.clear()


@pytest.fixture(autouse=True)
def _reset_practiceable_cache():
    """PERF-SUBJ-1: ``practiceable_topic_ids`` caches per process for 300 s,
    keyed on (exam, topics, limit). Tests reuse those keys over different seeds."""
    try:
        from app.study_os.pyq_practice import clear_practiceable_cache
    except ImportError:
        yield
        return
    clear_practiceable_cache()
    yield
    clear_practiceable_cache()


@pytest.fixture
def payments_on(monkeypatch):
    """MONEY-1: switch PAYMENTS_ENABLED on for tests of the paid flows.

    The flag defaults off, so suites that exercise Razorpay order/verify/book
    opt in with ``pytestmark = pytest.mark.usefixtures("payments_on")``.
    """
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "PAYMENTS_ENABLED", True)
    yield


@pytest.fixture
def payments_off(monkeypatch):
    """MONEY-1: pin PAYMENTS_ENABLED off regardless of the environment."""
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "PAYMENTS_ENABLED", False)
    yield


@pytest.fixture(autouse=True)
def _reset_entitlement_cache():
    """PLAN-GATE-1: entitlement is cached per process for 60 s; a test must
    never see another test's tier."""
    from app.payments import entitlement

    entitlement.invalidate()
    yield
    entitlement.invalidate()


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    """RATE-1: token buckets live at module scope; a test must never start
    with another test's spent bucket."""
    from app.core import rate_limit

    rate_limit.reset()
    yield
    rate_limit.reset()


@pytest.fixture
def subscriptions_on(monkeypatch):
    """PLAN-GATE-1: switch SUBSCRIPTIONS_ENABLED on (it defaults off)."""
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "SUBSCRIPTIONS_ENABLED", True)
    yield


@pytest.fixture
def subscriptions_off(monkeypatch):
    """PLAN-GATE-1: pin SUBSCRIPTIONS_ENABLED off regardless of the environment."""
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "SUBSCRIPTIONS_ENABLED", False)
    yield


# --- CI-XDIST-1: parallel runs (pytest -n auto --dist loadgroup) -----------
#
# Test modules that reach the CI Postgres service share two databases (ewp_it,
# snap_lock_it) and apply migrations or reset schemas in them, so two xdist
# workers must never run them at once. Such a module says so itself:
#
#     pytestmark = pytest.mark.shared_postgres
#
# and every marked test joins one xdist group; ``--dist loadgroup`` sends a
# whole group to a single worker, so they run one after another exactly as in
# a serial run, while every other test is spread across the workers. Without
# xdist the group is inert.
#
# The marker alone decides the grouping. tests/_shared_postgres.py only
# detects modules that look like they reach the database (a DSN name, psql, a
# Postgres driver, or a helper imported from such a module); one of those
# without the marker stops the run here rather than flaking later.
_SHARED_PG_GROUP = "shared_postgres"


def pytest_collection_modifyitems(config, items):
    unmarked: dict = {}
    for item in items:
        if item.get_closest_marker(_shared_postgres.MARKER) is not None:
            item.add_marker(pytest.mark.xdist_group(_SHARED_PG_GROUP))
        elif item.path not in unmarked:
            unmarked[item.path] = _shared_postgres.evidence(item.path)
    problems = [
        _shared_postgres.unmarked_message(path, reasons)
        for path, reasons in unmarked.items() if reasons
    ]
    if problems:
        raise pytest.UsageError("\n".join(["CI-XDIST-1 shared_postgres check failed:", *problems]))


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    # Lets the shared _psql helpers see which test is calling them.
    _shared_postgres.set_current_item(item)


@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown(item):
    _shared_postgres.set_current_item(None)
