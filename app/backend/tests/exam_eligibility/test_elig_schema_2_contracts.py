"""ELIG-SCHEMA-2 — golden verdicts, migration 322 statics, vocabulary parity,
linter on the synthetic packs, admin placement / scheme checks and the L6
profile endpoints."""
from __future__ import annotations

import asyncio
import copy
import json
import re
from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api import canonical
from app.eligibility import experience as vocab
from app.exam_eligibility.packs.linter import REPO_ROOT, lint_pack
from app.exam_eligibility.value_json import MODELS, SCHEMA_2_RULE_TYPES
from tests.exam_eligibility import _golden_snapshot
from tests.exam_eligibility.test_admin_elig_1 import CYCLE, STREAM, _BASE, _client, _RpcStub, _world
from tests.persona_questions._stub import SBStub

MIGRATIONS = REPO_ROOT / "app" / "supabase" / "migrations"
MIGRATION = MIGRATIONS / "322_elig_schema_2_rule_types.sql"
SQL = MIGRATION.read_text(encoding="utf-8")
PACKS = Path(__file__).resolve().parents[1] / "fixtures" / "eligibility_packs" / "schema2"
NEW_TYPES = sorted(SCHEMA_2_RULE_TYPES)


# ── golden: the seven core packs give byte-identical verdicts ───────────────

def test_golden_verdicts_are_byte_identical():
    snapshot = json.loads(_golden_snapshot.SNAPSHOT.read_text(encoding="utf-8"))
    current = _golden_snapshot.compute()
    assert len(snapshot) > 50
    assert sorted(k for k in snapshot if current.get(k) != snapshot[k]) == []
    assert current == snapshot


# ── migration 322 statics ───────────────────────────────────────────────────

def test_migration_number_is_unique_and_transactional():
    assert [p.name for p in MIGRATIONS.glob("322_*.sql")] == [MIGRATION.name]
    body = re.sub(r"--[^\n]*", "", SQL)
    assert body.lstrip().startswith("begin;") and body.rstrip().endswith("commit;")


def test_migration_rebuilds_the_rule_type_check_with_every_type():
    m = re.search(r"rule_type_check check \(rule_type in \((.*?)\)\);", SQL, re.S)
    listed = set(re.findall(r"'([a-z_0-9]+)'", m.group(1)))
    assert SCHEMA_2_RULE_TYPES <= listed
    assert len(listed) == 30
    assert listed <= set(MODELS) | {"age_min", "age_max", "education_min_level", "nationality", "gender",
                                    "attempts_max", "discipline", "min_percentage", "certification",
                                    "stream_availability", "experience_min_years",
                                    "qualification_combination"}


@pytest.mark.parametrize("rule_type", NEW_TYPES)
def test_each_new_type_has_a_validator_and_a_scope_all_check(rule_type):
    assert f"create or replace function public.is_valid_{rule_type}(j jsonb)" in SQL
    m = re.search(rf"constraint ecse_{rule_type}_json_check check \((.*?)\)\)\)[,;]", SQL, re.S)
    assert m, rule_type
    assert "scope = 'all'" in m.group(1) and f"is_valid_{rule_type}(value_json" in m.group(1)


def test_placement_is_enforced_in_sql():
    assert re.search(r"'category_scheme'\s+or \(scope = 'all' and stream_id is null", SQL)
    assert re.search(r"'age_relaxation_policy'\s+or \(scope = 'all' and stream_id is not null", SQL)


def test_new_aspirant_tables_follow_sec_fix_1():
    for table in ("aspirant_physical", "aspirant_languages"):
        assert f"alter table public.{table} enable row level security;" in SQL
        assert f"create policy {table}_owner_select on public.{table}\n  for select to authenticated " \
               f"using (user_id = auth.uid());" in SQL
        assert f"revoke insert, update, delete, truncate on public.{table} from anon, authenticated;" in SQL
        assert f"revoke all on public.{table} from anon;" in SQL
        assert not re.search(rf"create policy \w+ on public\.{table}\s+for (insert|update|delete|all)", SQL)


def test_no_health_detail_beyond_the_measurement_columns():
    m = re.search(r"create table if not exists public\.aspirant_physical \((.*?)\n\);", SQL, re.S)
    cols = {line.split()[0] for line in m.group(1).splitlines()
            if line.strip() and not line.strip().startswith(("constraint", "check"))}
    assert cols == {"user_id", "height_cm", "chest_cm", "chest_expanded_cm", "weight_kg", "updated_at"}


def test_migration_writes_no_rows():
    body = re.sub(r"\$\$.*?\$\$", "", re.sub(r"--[^\n]*", "", SQL), flags=re.S)
    assert not re.search(r"\b(insert\s+into|delete\s+from)\b", body, re.I)
    assert not re.search(r"\bupdate\s+public\.\w+\s+set\b", body, re.I)


# ── vocabulary parity: SQL arrays == Python tuples ──────────────────────────

def _sql_array(fn: str) -> list[str]:
    m = re.search(rf"function public\.{fn}\(\) returns text\[\].*?select array\[(.*?)\];", SQL, re.S)
    return re.findall(r"'([^']+)'", m.group(1))


@pytest.mark.parametrize("fn,values", [
    ("_elig_subjects", vocab.SUBJECTS),
    ("_elig_languages", vocab.LANGUAGES),
    ("_elig_state_codes", vocab.STATE_CODES),
    ("_elig_pwbd_codes", vocab.PWBD_CODES),
    ("_elig_marital_statuses", vocab.MARITAL_STATUSES),
    ("_elig_nationality_statuses", vocab.NATIONALITY_STATUSES),
    ("_elig_esm_release_modes", vocab.ESM_RELEASE_MODES),
])
def test_vocabulary_parity(fn, values):
    assert sorted(_sql_array(fn)) == sorted(values)


def test_language_levels_parity():
    m = re.search(r"studied_at_level in \(([^)]*)\)", SQL)
    assert sorted(re.findall(r"'([^']+)'", m.group(1))) == sorted(vocab.LANGUAGE_LEVELS)


# ── linter: one synthetic pack per type ─────────────────────────────────────

PACK_FILES = sorted(PACKS.glob("*.synthetic.json"))


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _lint(pack):
    return lint_pack(pack, known_stream_keys=["general", "depr", "dsim"])


def test_one_synthetic_pack_per_new_type():
    names = {p.name.removesuffix(".synthetic.json") for p in PACK_FILES}
    assert names == set(NEW_TYPES) | {"changed_shapes"}
    assert not list((REPO_ROOT / "workbench" / "eligibility" / "packs").glob("*synthetic*"))


@pytest.mark.parametrize("path", PACK_FILES, ids=lambda p: p.stem)
def test_synthetic_pack_is_clean(path):
    report = _lint(_load(path))
    assert report["ok"] is True, report["errors"]


@pytest.mark.parametrize("path", [p for p in PACK_FILES if p.stem != "changed_shapes.synthetic"],
                         ids=lambda p: p.stem)
def test_synthetic_pack_rejects_a_malformed_value(path):
    pack = _load(path)
    rule_type = path.name.removesuffix(".synthetic.json")
    idx = next(i for i, r in enumerate(pack["rules"]) if r["rule_type"] == rule_type)
    pack["rules"][idx]["value_json"] = {**pack["rules"][idx]["value_json"], "surprise": 1}
    report = _lint(pack)
    assert report["ok"] is False
    assert any(e["path"].startswith(f"rules.{idx}.value_json") for e in report["errors"]), report["errors"]


def test_linter_placement_and_scheme_errors():
    scheme = _load(PACKS / "category_scheme.synthetic.json")
    bad = copy.deepcopy(scheme)
    i = next(i for i, r in enumerate(bad["rules"]) if r["rule_type"] == "category_scheme")
    bad["rules"][i]["stream_key"] = "general"
    assert "rule_placement" in {e["code"] for e in _lint(bad)["errors"]}
    bad = copy.deepcopy(scheme)
    j = next(i for i, r in enumerate(bad["rules"]) if r["key"] == "relax-nt-b")
    bad["rules"][j]["value_json"]["category"] = "general"  # not in the MH scheme
    assert "category_not_in_scheme" in {e["code"] for e in _lint(bad)["errors"]}

    policy = _load(PACKS / "age_relaxation_policy.synthetic.json")
    k = next(i for i, r in enumerate(policy["rules"]) if r["rule_type"] == "age_relaxation_policy")
    policy["rules"][k]["stream_key"] = None
    assert "rule_placement" in {e["code"] for e in _lint(policy)["errors"]}


def test_linter_new_type_scope_must_be_all():
    pack = _load(PACKS / "marital_status.synthetic.json")
    i = next(i for i, r in enumerate(pack["rules"]) if r["rule_type"] == "marital_status")
    pack["rules"][i]["scope"] = "general"
    assert _lint(pack)["ok"] is False


# ── admin: placement and scheme on the cycle-rule writer ────────────────────

_MH = {"scheme": "state", "state_code": "MH", "non_domicile_category": "open",
       "categories": ["sc", "st", "obc", "nt_b", "ews", "open"]}


def _post(sb, body):
    return _client(sb).post(f"{_BASE}/cycles/{CYCLE}/rules", json=body)


def test_admin_category_scheme_is_cycle_wide_only():
    assert _post(_RpcStub(_world()), {"rule_type": "category_scheme", "value_json": _MH,
                                      "explainer": "x"}).status_code == 200
    r = _post(_RpcStub(_world()), {"rule_type": "category_scheme", "value_json": _MH, "stream_id": STREAM,
                                   "explainer": "x"})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "invalid_value_json"


def test_admin_age_relaxation_policy_is_per_stream_only():
    body = {"rule_type": "age_relaxation_policy", "value_json": {"none": True}, "explainer": "x"}
    assert _post(_RpcStub(_world()), {**body, "stream_id": STREAM}).status_code == 200
    assert _post(_RpcStub(_world()), body).status_code == 422


def test_admin_relaxation_category_must_be_in_the_cycles_scheme():
    sb = _RpcStub(_world())
    assert _post(sb, {"rule_type": "category_scheme", "value_json": _MH, "explainer": "x"}).status_code == 200
    relax = {"kind": "category", "years": 5, "category": "general", "requires_reserved_posts": False,
             "cumulative_with_category": False, "method": "standard"}
    r = _post(sb, {"rule_type": "age_relaxation", "value_json": relax, "explainer": "x"})
    assert r.status_code == 422, r.text
    assert _post(sb, {"rule_type": "age_relaxation", "value_json": {**relax, "category": "nt_b"},
                      "explainer": "x"}).status_code == 200


# ── L6 profile endpoints ────────────────────────────────────────────────────

U = {"id": "u1", "email": "a@example.com"}


@pytest.fixture
def api(monkeypatch):
    sb = SBStub({"profiles": [{"id": "u1", "category": "obc"}, {"id": "u3"}], "aspirant_reservations": [], "aspirant_physical": [],
                 "aspirant_languages": [],
                 "aspirant_education": [{"id": "e1", "user_id": "u1", "level": "12th"},
                                        {"id": "e2", "user_id": "u2", "level": "12th"}]})
    events: list[str] = []
    monkeypatch.setattr(canonical, "get_supabase_admin", lambda: sb)
    monkeypatch.setattr(canonical, "enqueue_eligibility_recompute", lambda _sb, _u, reason, **k: events.append(reason))
    return sb, events


def _run(coro):
    return asyncio.run(coro)


def test_eligibility_details_round_trip(api):
    sb, events = api
    body = canonical.EligibilityDetailsIn(marital_status="unmarried", nationality_status="nepal",
                                          esm_service_years=6, esm_release_mode="medical", pwd_type="one leg")
    _run(canonical.update_eligibility_details(body, U))
    out = _run(canonical.get_eligibility_details(U))["item"]
    assert out == {"marital_status": "unmarried", "nationality_status": "nepal", "esm_service_years": 6.0,
                   "esm_release_mode": "medical", "pwd_type": "OL"}
    assert events == ["profile.eligibility_details_updated"]
    assert sb.db["aspirant_reservations"][0]["category"] == "obc"  # NOT NULL: taken from the profile
    # Only the fields sent are written.
    _run(canonical.update_eligibility_details(canonical.EligibilityDetailsIn(marital_status="married"), U))
    assert _run(canonical.get_eligibility_details(U))["item"]["nationality_status"] == "nepal"


def test_eligibility_details_need_a_category_for_a_first_reservations_row(api):
    sb, events = api
    u3 = {"id": "u3", "email": "c@example.com"}
    with pytest.raises(HTTPException) as exc:
        _run(canonical.update_eligibility_details(canonical.EligibilityDetailsIn(esm_service_years=4), u3))
    assert exc.value.status_code == 422 and exc.value.detail["error"] == "category_required"
    _run(canonical.update_eligibility_details(canonical.EligibilityDetailsIn(marital_status="married"), u3))
    assert sb.db["aspirant_reservations"] == [] and events == ["profile.eligibility_details_updated"]


@pytest.mark.parametrize("bad", [{"marital_status": "single"}, {"nationality_status": "indian"},
                                 {"esm_release_mode": "fired"}, {"pwd_type": "flu"},
                                 {"esm_service_years": -1}, {"surprise": 1}])
def test_eligibility_details_rejects_bad_values(bad):
    with pytest.raises(ValidationError):
        canonical.EligibilityDetailsIn(**bad)


def test_subjects_endpoint_owns_the_record(api):
    sb, events = api
    out = _run(canonical.update_education_subjects(
        "e1", canonical.SubjectsIn(subjects=["physics", "mathematics", "physics"], duration_years=4), U))
    assert out["item"]["subjects"] == ["mathematics", "physics"] and out["item"]["duration_years"] == 4
    with pytest.raises(HTTPException) as exc:
        _run(canonical.update_education_subjects("e2", canonical.SubjectsIn(subjects=["physics"]), U))
    assert exc.value.status_code == 404
    with pytest.raises(ValidationError):
        canonical.SubjectsIn(subjects=["astrology"])
    assert events == ["profile.education_subjects_updated"]


def test_physical_round_trip_and_validation(api):
    sb, events = api
    _run(canonical.update_physical(canonical.PhysicalIn(height_cm=171.5, chest_cm=80, chest_expanded_cm=85), U))
    item = _run(canonical.get_physical(U))["item"]
    assert (item["height_cm"], item["chest_cm"], item["chest_expanded_cm"], item["weight_kg"]) == (171.5, 80, 85, None)
    assert set(sb.db["aspirant_physical"][0]) - {"id"} == {"user_id", "height_cm", "chest_cm", "chest_expanded_cm",
                                                          "weight_kg", "updated_at"}
    with pytest.raises(ValidationError):
        canonical.PhysicalIn(chest_cm=85, chest_expanded_cm=80)
    with pytest.raises(ValidationError):
        canonical.PhysicalIn(blood_group="O+")
    assert events == ["profile.physical_updated"]


def test_languages_replace_all(api):
    sb, events = api
    first = canonical.LanguagesIn(items=[{"language": "marathi", "can_read": True, "can_write": True,
                                          "can_speak": True}, {"language": "hindi", "can_speak": True}])
    _run(canonical.replace_languages(first, U))
    assert sorted(r["language"] for r in _run(canonical.list_languages(U))["items"]) == ["hindi", "marathi"]
    _run(canonical.replace_languages(canonical.LanguagesIn(items=[{"language": "marathi", "can_read": True}]), U))
    rows = _run(canonical.list_languages(U))["items"]
    assert [(r["language"], r["can_read"], r["can_write"]) for r in rows] == [("marathi", True, None)]
    with pytest.raises(ValidationError):
        canonical.LanguagesIn(items=[{"language": "marathi"}, {"language": "marathi"}])
    with pytest.raises(ValidationError):
        canonical.LanguagesIn(items=[{"language": "klingon"}])
    assert events == ["profile.languages_updated"] * 2
