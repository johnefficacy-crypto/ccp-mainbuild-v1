"""NOTES-1 — scripts/load_topic_notes.py.

In-memory Supabase (the shared ``SBStub`` test double) wrapped in a recorder,
so every test can assert exactly which tables were written and which RPCs were
called. Pins (letters from the NOTES-1 brief):

  a  insert shape, including is_active=False (D7: the DB default is TRUE)
  b  dry run performs zero writes
  c  any validation error -> zero writes for every file, and zero DB access
  d  missing / ambiguous topic or microtopic -> error, zero writes
  e  update refused unless reviewer_status in (pending, needs_correction)
  f  update refused when the card is active
  g  update refused when it drops a stored section key without replaces[]
  h  card_code owned by another content_type -> refused
  i  never calls cms_review/cms_activate_content_card, never writes links
     directly (NOTES-2: the only link change is the N1 rekey RPC)
  N1 (NOTES-2) a replaces[] update rewrites links in the same RPC call as the
     body write, links first; removing a key without replaces[] stays refused
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from tests.persona_questions._stub import SBStub

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location("load_topic_notes", _ROOT / "scripts" / "load_topic_notes.py")
ltn = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("load_topic_notes", ltn)
_SPEC.loader.exec_module(ltn)

FIXTURE = Path(__file__).resolve().parents[1] / "content" / "fixtures" / "topic_note" / "fin-tvm-annuities.json"
TODAY = "2026-12-01"

SUBJ = "00000000-0000-4000-8000-000000000001"
TOPIC = "00000000-0000-4000-8000-000000000010"
MICRO = "00000000-0000-4000-8000-000000000011"
OTHER_MICRO = "00000000-0000-4000-8000-000000000012"

_WRITE_OPS = ("insert", "update", "upsert", "delete")


class _RecQuery:
    def __init__(self, inner, name, log):
        self._inner, self._name, self._log = inner, name, log

    def __getattr__(self, attr):
        target = getattr(self._inner, attr)
        if not callable(target):
            return target

        def call(*a, **k):
            if attr in _WRITE_OPS:
                self._log.append((self._name, attr))
            out = target(*a, **k)
            return self if out is self._inner else out

        return call


class RecordingSB(SBStub):
    def __init__(self, db):
        super().__init__(db)
        self.writes: list[tuple[str, str]] = []
        self.reads: list[str] = []
        self.rpcs: list[str] = []
        self.rekey_params: list[dict] = []
        self.events: list[tuple[str, str]] = []

    def table(self, name):
        self.reads.append(name)
        return _RecQuery(super().table(name), name, self.writes)

    def rpc(self, name, params=None):
        self.rpcs.append(name)
        if name == "cms_rekey_topic_note":
            return _RekeyCall(self, params or {})
        return super().rpc(name, params)


class _RekeyCall:
    """Emulates migration 341's cms_rekey_topic_note: links on each replaced key
    move to the new key, then the body is written, in one call. ``events``
    records the order. (The real ordering and triggers are proven against
    Postgres in tests/content/test_notes_2_migration_integration.py.)"""

    def __init__(self, sb, params):
        self.sb, self.p = sb, params

    def execute(self):
        sb, p = self.sb, self.p
        sb.rekey_params.append(p)
        for link in sb.db.setdefault("content_card_links", []):
            if link["card_id"] == p["p_card_id"] and link.get("section_key") in p["p_renames"]:
                link["section_key"] = p["p_renames"][link["section_key"]]
                sb.events.append(("link", link["id"]))
        for card in sb.db["content_cards"]:
            if card["id"] == p["p_card_id"]:
                card.update(name=p["p_name"], topic_id=p["p_topic_id"],
                            microtopic_id=p["p_microtopic_id"], body=p["p_body"],
                            body_schema="ccp.topic_note/v1")
                sb.events.append(("body", card["id"]))

        class _R:
            data = {"ok": True, "links_rekeyed": sum(1 for e in sb.events if e[0] == "link")}
        return _R()


def _db(**extra):
    db = {
        "subjects": [{"id": SUBJ, "slug": "finance", "name": "Finance"}],
        "topics": [
            {"id": TOPIC, "subject_id": SUBJ, "parent_topic_id": None,
             "name": "Time Value of Money", "level": "topic"},
            {"id": MICRO, "subject_id": SUBJ, "parent_topic_id": TOPIC,
             "name": "Annuities", "level": "microtopic"},
            {"id": OTHER_MICRO, "subject_id": SUBJ, "parent_topic_id": TOPIC,
             "name": "Perpetuities", "level": "microtopic"},
        ],
        "content_cards": [],
        "content_card_links": [],
    }
    for k, v in extra.items():
        db[k] = v
    return db


@pytest.fixture
def note() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _write(tmp_path: Path, note: dict, name: str = "n.json") -> Path:
    p = tmp_path / name
    p.write_text(json.dumps(note, ensure_ascii=False), encoding="utf-8")
    return p


def _run(sb, *paths, live=False):
    argv = [str(p) for p in paths] + ["--today", TODAY]
    if live:
        argv.append("--live")
    return ltn.main(argv, supabase=sb)


def _existing(note, **over):
    row = {
        "id": "card-1", "card_code": note["card_code"], "content_type": "topic_note",
        "card_subtype": "note", "name": note["title"], "topic_id": TOPIC, "microtopic_id": MICRO,
        "body": copy.deepcopy(note), "body_schema": "ccp.topic_note/v1",
        "reviewer_status": "pending", "is_active": False,
    }
    row.update(over)
    return row


# ── a: insert shape (D7 pin) ────────────────────────────────────────────────

def test_a_insert_writes_inactive_pending_topic_note(tmp_path, note):
    sb = RecordingSB(_db())
    assert _run(sb, _write(tmp_path, note), live=True) == 0
    assert sb.writes == [("content_cards", "insert")]
    [card] = sb.db["content_cards"]
    assert card["is_active"] is False  # D7: never rely on the DB default (TRUE)
    assert card["reviewer_status"] == "pending"
    assert card["content_type"] == "topic_note"
    assert card["card_subtype"] == "note"
    assert card["body_schema"] == "ccp.topic_note/v1"
    assert card["card_code"] == "fin-tvm-annuities"
    assert card["name"] == note["title"]
    assert (card["topic_id"], card["microtopic_id"]) == (TOPIC, MICRO)


def test_resolved_ids_go_into_stored_copy_not_source(tmp_path, note):
    note["sections"][2]["topic_ref"] = {"microtopic_name": "perpetuities"}
    src = _write(tmp_path, note)
    before = src.read_text(encoding="utf-8")
    sb = RecordingSB(_db())
    assert _run(sb, src, live=True) == 0
    body = sb.db["content_cards"][0]["body"]
    assert body["topic_ref"]["topic_id"] == TOPIC
    assert body["topic_ref"]["microtopic_id"] == MICRO
    assert body["sections"][2]["topic_ref"]["microtopic_id"] == OTHER_MICRO
    assert src.read_text(encoding="utf-8") == before


# ── b: dry run ──────────────────────────────────────────────────────────────

def test_b_dry_run_is_the_default_and_writes_nothing(tmp_path, note):
    sb = RecordingSB(_db())
    assert _run(sb, _write(tmp_path, note)) == 0
    assert sb.writes == []
    assert sb.db["content_cards"] == []


# ── c: all-or-nothing validation ────────────────────────────────────────────

def test_c_one_invalid_file_means_no_writes_and_no_db_access(tmp_path, note):
    good = _write(tmp_path, note, "a.json")
    bad_note = copy.deepcopy(note)
    bad_note["card_code"] = "fin-tvm-other"
    bad_note["sections"][1]["key"] = bad_note["sections"][0]["key"]  # duplicate key
    bad = _write(tmp_path, bad_note, "b.json")
    sb = RecordingSB(_db())
    assert _run(sb, good, bad, live=True) == 1
    assert sb.writes == []
    assert sb.reads == []  # validation runs before any database access


def test_non_note_json_is_skipped(tmp_path, note):
    _write(tmp_path, note, "n.json")
    _write(tmp_path, {"schema": "ccp.subject/v1"}, "subject.json")
    sb = RecordingSB(_db())
    assert _run(sb, tmp_path, live=True) == 0
    assert len(sb.db["content_cards"]) == 1


# ── d: resolution ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("mutate", [
    lambda n: n["topic_ref"].update(topic_name="Nonexistent Topic"),
    lambda n: n["topic_ref"].update(microtopic_name="Nonexistent Micro"),
    lambda n: n.update(subject="no-such-subject"),
    lambda n: n["sections"][0].update(topic_ref={"microtopic_name": "Nope"}),
])
def test_d_missing_resolution_blocks_all_writes(tmp_path, note, mutate):
    other = copy.deepcopy(note)
    other["card_code"] = "fin-tvm-second"
    mutate(note)
    sb = RecordingSB(_db())
    assert _run(sb, _write(tmp_path, note, "a.json"), _write(tmp_path, other, "b.json"), live=True) == 1
    assert sb.writes == []


def test_d_ambiguous_topic_blocks(tmp_path, note):
    db = _db()
    db["topics"].append({"id": "dup", "subject_id": SUBJ, "parent_topic_id": None,
                         "name": " time value of money ", "level": "topic"})
    sb = RecordingSB(db)
    assert _run(sb, _write(tmp_path, note), live=True) == 1
    assert sb.writes == []


def test_d_ambiguous_microtopic_blocks(tmp_path, note):
    db = _db()
    db["topics"].append({"id": "dup", "subject_id": SUBJ, "parent_topic_id": TOPIC,
                         "name": "ANNUITIES", "level": "microtopic"})
    sb = RecordingSB(db)
    assert _run(sb, _write(tmp_path, note), live=True) == 1
    assert sb.writes == []


def test_d_topic_id_from_another_subject_blocks(tmp_path, note):
    db = _db()
    db["topics"].append({"id": "00000000-0000-4000-8000-0000000000ff", "subject_id": "other",
                         "parent_topic_id": None, "name": "Time Value of Money", "level": "topic"})
    note["topic_ref"]["topic_id"] = "00000000-0000-4000-8000-0000000000ff"
    sb = RecordingSB(db)
    assert _run(sb, _write(tmp_path, note), live=True) == 1
    assert sb.writes == []


def test_topic_name_match_is_trimmed_and_case_insensitive(tmp_path, note):
    note["topic_ref"]["topic_name"] = "  time VALUE of money "
    sb = RecordingSB(_db())
    assert _run(sb, _write(tmp_path, note), live=True) == 0


# ── e/f/g/h: update guards ──────────────────────────────────────────────────

@pytest.mark.parametrize("status", ["verified", "rejected"])
def test_e_update_refused_outside_pending_or_needs_correction(tmp_path, note, status):
    changed = copy.deepcopy(note)
    changed["title"] = "Annuities, revised"
    sb = RecordingSB(_db(content_cards=[_existing(note, reviewer_status=status)]))
    assert _run(sb, _write(tmp_path, changed), live=True) == 1
    assert sb.writes == []


@pytest.mark.parametrize("status", ["pending", "needs_correction"])
def test_e_update_allowed_for_pending_or_needs_correction(tmp_path, note, status):
    changed = copy.deepcopy(note)
    changed["title"] = "Annuities, revised"
    sb = RecordingSB(_db(content_cards=[_existing(note, reviewer_status=status)]))
    assert _run(sb, _write(tmp_path, changed), live=True) == 0
    assert sb.writes == [("content_cards", "update")]
    card = sb.db["content_cards"][0]
    assert card["name"] == "Annuities, revised"
    assert card["reviewer_status"] == status  # update never touches review state
    assert card["is_active"] is False


def test_f_update_refused_when_card_is_active(tmp_path, note):
    changed = copy.deepcopy(note)
    changed["title"] = "Annuities, revised"
    sb = RecordingSB(_db(content_cards=[_existing(note, is_active=True)]))
    assert _run(sb, _write(tmp_path, changed), live=True) == 1
    assert sb.writes == []


def test_g_update_refused_when_section_key_removed_without_replaces(tmp_path, note):
    changed = copy.deepcopy(note)
    changed["sections"][3]["key"] = "nominal-vs-effective"
    for r in changed["remember"]:
        if r.get("section_key") == "rates":
            r["section_key"] = "nominal-vs-effective"
    sb = RecordingSB(_db(content_cards=[_existing(note)]))
    assert _run(sb, _write(tmp_path, changed), live=True) == 1
    assert sb.writes == []


def _renamed(note):
    changed = copy.deepcopy(note)
    changed["sections"][3]["key"] = "nominal-vs-effective"
    changed["sections"][3]["replaces"] = ["rates"]
    for r in changed["remember"]:
        if r.get("section_key") == "rates":
            r["section_key"] = "nominal-vs-effective"
    return changed


def _section_link(lid, key, status="pending"):
    return {"id": lid, "card_id": "card-1", "question_id": f"q-{lid}", "section_key": key,
            "relevance": "primary", "reviewer_status": status}


def test_g_rename_with_replaces_is_allowed(tmp_path, note):
    sb = RecordingSB(_db(content_cards=[_existing(note)]))
    assert _run(sb, _write(tmp_path, _renamed(note)), live=True) == 0
    # The body write goes through the rekey RPC, never a plain table update.
    assert sb.writes == []
    assert sb.rpcs == ["cms_rekey_topic_note"]
    assert [s["key"] for s in sb.db["content_cards"][0]["body"]["sections"]][3] == "nominal-vs-effective"


def test_n1_replaces_update_rewrites_links_before_body_write(tmp_path, note):
    links = [_section_link("l-rates", "rates"), _section_link("l-rates-v", "rates", "verified"),
             _section_link("l-other", "perpetuity")]
    sb = RecordingSB(_db(content_cards=[_existing(note)], content_card_links=links))
    assert _run(sb, _write(tmp_path, _renamed(note)), live=True) == 0
    [params] = sb.rekey_params
    assert params["p_card_id"] == "card-1"
    assert params["p_renames"] == {"rates": "nominal-vs-effective"}
    assert params["p_body"]["sections"][3]["key"] == "nominal-vs-effective"
    assert params["p_body"]["topic_ref"]["topic_id"] == TOPIC  # the resolved copy
    # Links first, then the body, in one call.
    assert sb.events == [("link", "l-rates"), ("link", "l-rates-v"), ("body", "card-1")]
    keys = {l["id"]: l["section_key"] for l in sb.db["content_card_links"]}
    assert keys == {"l-rates": "nominal-vs-effective", "l-rates-v": "nominal-vs-effective",
                    "l-other": "perpetuity"}
    # The rekey never changes review state.
    assert {l["id"]: l["reviewer_status"] for l in sb.db["content_card_links"]} == {
        "l-rates": "pending", "l-rates-v": "verified", "l-other": "pending"}
    card = sb.db["content_cards"][0]
    assert (card["reviewer_status"], card["is_active"]) == ("pending", False)


def test_n1_rename_dry_run_plans_but_does_not_call_rpc(tmp_path, note):
    sb = RecordingSB(_db(content_cards=[_existing(note)],
                         content_card_links=[_section_link("l-rates", "rates")]))
    assert _run(sb, _write(tmp_path, _renamed(note))) == 0
    assert sb.rpcs == [] and sb.writes == []
    assert sb.db["content_card_links"][0]["section_key"] == "rates"


def test_n1_replaces_of_key_not_in_stored_body_is_not_a_rename(tmp_path, note):
    # A historical replaces[] entry (old key already gone) needs no rekey: plain update.
    stored = copy.deepcopy(note)
    changed = copy.deepcopy(note)
    changed["title"] = "Annuities, revised"
    changed["sections"][3]["replaces"] = ["old-rates"]
    sb = RecordingSB(_db(content_cards=[_existing(stored)]))
    assert _run(sb, _write(tmp_path, changed), live=True) == 0
    assert sb.rpcs == []
    assert sb.writes == [("content_cards", "update")]


def test_n1_removed_key_without_replaces_is_still_refused_with_links(tmp_path, note):
    changed = copy.deepcopy(note)
    changed["sections"][3]["key"] = "nominal-vs-effective"
    for r in changed["remember"]:
        if r.get("section_key") == "rates":
            r["section_key"] = "nominal-vs-effective"
    sb = RecordingSB(_db(content_cards=[_existing(note)],
                         content_card_links=[_section_link("l-rates", "rates")]))
    assert _run(sb, _write(tmp_path, changed), live=True) == 1
    assert sb.writes == [] and sb.rpcs == []
    assert sb.db["content_card_links"][0]["section_key"] == "rates"


def test_h_card_code_owned_by_another_content_type_is_refused(tmp_path, note):
    other = _existing(note, content_type="reasoning_strategy", card_subtype="approach",
                      body=None, body_schema=None)
    sb = RecordingSB(_db(content_cards=[other]))
    assert _run(sb, _write(tmp_path, note), live=True) == 1
    assert sb.writes == []


def test_unchanged_note_writes_nothing(tmp_path, note):
    sb = RecordingSB(_db())
    path = _write(tmp_path, note)
    assert _run(sb, path, live=True) == 0
    sb.writes.clear()
    assert _run(sb, path, live=True) == 0
    assert sb.writes == []


# ── i: never reviews, activates or links ────────────────────────────────────

def test_i_loader_never_reviews_activates_or_links(tmp_path, note):
    changed = copy.deepcopy(note)
    changed["card_code"] = "fin-tvm-second"
    sb = RecordingSB(_db(content_cards=[_existing(note, reviewer_status="needs_correction")]))
    note["title"] = "Annuities, revised"
    assert _run(sb, _write(tmp_path, note, "a.json"), _write(tmp_path, changed, "b.json"), live=True) == 0
    assert sb.rpcs == []
    assert {t for t, _op in sb.writes} == {"content_cards"}
    assert sb.db["content_card_links"] == []
    assert all(c["is_active"] is False for c in sb.db["content_cards"])
    src = (_ROOT / "scripts" / "load_topic_notes.py").read_text(encoding="utf-8")
    code = src.split('"""', 2)[2]  # skip the module docstring, which names them
    # The only RPC is the N1 rekey; never a review or activation RPC.
    assert code.count(".rpc(") == 1 and "sb.rpc(REKEY_RPC" in code
    assert "cms_review" not in code and "cms_activate" not in code
    assert "content_card_links" not in code


# ── plan report / CLI ───────────────────────────────────────────────────────

def test_json_plan_report(tmp_path, note, monkeypatch):
    monkeypatch.setattr(ltn, "REPORT_DIR", tmp_path / "reports")
    sb = RecordingSB(_db())
    assert ltn.main([str(_write(tmp_path, note)), "--today", TODAY, "--json"], supabase=sb) == 0
    [report] = list((tmp_path / "reports").glob("load_topic_notes_*.json"))
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["live"] is False
    [row] = data["plan"]
    assert row["action"] == "insert"
    assert (row["subject"], row["topic"], row["microtopic"]) == ("finance", "Time Value of Money", "Annuities")
    assert row["words"] > 0 and row["est_minutes"] == 3


def test_help_needs_no_network(capsys):
    with pytest.raises(SystemExit) as exc:
        ltn.main(["--help"])
    assert exc.value.code == 0
    assert "Dry run by default" in capsys.readouterr().out
