"""ELIG-3 L1 — pack format and linter. One good and one bad case per check."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from app.exam_eligibility.packs import lint as lint_cli
from app.exam_eligibility.packs.linter import REPO_ROOT, SourceFiles, lint_pack, safe_repo_path
from app.exam_eligibility.packs.models import pack_json_schema
from app.exam_eligibility.packs.text import normalise, quote_match, quote_on_pages, same_text, split_pages

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "eligibility_packs"
PACK_PATH = FIXTURES / "rbi-grade-b-2026.json"
PACKS_DIR = REPO_ROOT / "workbench" / "eligibility" / "packs"


def _pack() -> dict:
    return json.loads(PACK_PATH.read_text(encoding="utf-8"))


def _sources(**over) -> SourceFiles:
    base = {"manifest": (FIXTURES / "rbi-grade-b-2026.manifest.json").read_bytes(),
            "text": (FIXTURES / "rbi-grade-b-2026.txt").read_bytes(),
            "server_text": (FIXTURES / "rbi-grade-b-2026.server.txt").read_bytes()}
    base.update(over)
    return SourceFiles(**base)


def _lint(pack, **kw):
    kw.setdefault("sources", _sources())
    kw.setdefault("known_stream_keys", ["general"])
    return lint_pack(pack, **kw)


def _codes(report) -> set[str]:
    return {e["code"] for e in report["errors"]}


def _rule(pack, key):
    return next(r for r in pack["rules"] if r["key"] == key)


def test_fixture_pack_is_clean_from_the_repo_files():
    report = lint_pack(_pack(), known_stream_keys=["general"])
    assert report["ok"] is True, report["errors"]
    assert report["warnings"] == []
    assert report["summary"] == {
        "rules": 10, "cycle_rules": 9, "baseline_rules": 1, "streams": 3,
        "streams_to_create_if_missing": 2, "not_modelled": 1, "page_count": 3}


@pytest.mark.parametrize("mutate", [
    lambda p: p.update(pack_version=2),
    lambda p: p.update(surprise=True),
    lambda p: p["rules"][0].pop("evidence_quote"),
    lambda p: p["rules"][0].update(page_start=0),
    lambda p: p["streams"][0].update(stream_key="Has Spaces"),
    lambda p: p["cycle"].update(expected_notification_date="29-04-2026"),
    lambda p: p["source"].update(document_kind="syllabus"),
    lambda p: p.update(rules=[]),
])
def test_schema_invalid(mutate):
    pack = _pack()
    mutate(pack)
    report = _lint(pack)
    assert report["ok"] is False and _codes(report) == {"schema_invalid"}


def test_duplicate_rule_key():
    pack = _pack()
    _rule(pack, "relax-st")["key"] = "relax-sc"
    assert "duplicate_rule_key" in _codes(_lint(pack))


def test_duplicate_stream_key():
    pack = _pack()
    pack["streams"].append(copy.deepcopy(pack["streams"][1]))
    assert "duplicate_stream_key" in _codes(_lint(pack))


def test_invalid_value_json_reports_the_field_path():
    pack = _pack()
    _rule(pack, "dob-window")["value_json"]["born_on_or_after"] = "1996-13-40"
    report = _lint(pack)
    err = next(e for e in report["errors"] if e["code"] == "invalid_value_json")
    assert err["path"] == "rules.0.value_json.born_on_or_after"


@pytest.mark.parametrize("patch", [
    {"scope": "everyone"},
    {"rule_type": "shoe_size"},
    {"value_num": None},                       # attempts_max: a bare null
    {"value_num": None, "value_text": "many"},  # text other than 'unlimited'
    {"value_num": 2.5},                        # not a whole number
])
def test_invalid_rule(patch):
    pack = _pack()
    _rule(pack, "attempts-general").update(patch)
    assert "invalid_rule" in _codes(_lint(pack))


@pytest.mark.parametrize("text", ["unlimited", "Unlimited", " UNLIMITED "])
def test_attempts_max_unlimited_is_accepted(text):
    pack = _pack()
    _rule(pack, "attempts-general").update(value_num=None, value_text=text)
    report = _lint(pack)
    assert report["ok"], report["errors"]


def test_cycle_only_type_on_baseline():
    pack = _pack()
    _rule(pack, "relax-obc")["layer"] = "baseline"
    assert "cycle_only_on_baseline" in _codes(_lint(pack))


@pytest.mark.parametrize("rule_type", ["age_min", "age_max"])
def test_baseline_age_rule(rule_type):
    pack = _pack()
    _rule(pack, "general-min-education").update(rule_type=rule_type, value_num=21, value_text=None)
    assert "baseline_age_rule" in _codes(_lint(pack))


def test_duplicate_rule_identity_non_relaxation():
    pack = _pack()
    twin = copy.deepcopy(_rule(pack, "posts-depr"))
    twin["key"] = "posts-depr-again"
    pack["rules"].append(twin)
    assert "duplicate_rule_identity" in _codes(_lint(pack))


def test_duplicate_rule_identity_age_relaxation_uses_kind_category_qualification_label():
    pack = _pack()
    twin = copy.deepcopy(_rule(pack, "relax-sc"))
    twin["key"] = "relax-sc-again"
    twin["value_json"]["years"] = 7              # a different value is still the same rule
    pack["rules"].append(twin)
    assert "duplicate_rule_identity" in _codes(_lint(pack))
    twin["value_json"]["label"] = "SC, second clause"   # a different label is a different rule
    assert "duplicate_rule_identity" not in _codes(_lint(pack))


def test_same_rule_on_both_layers_is_not_a_duplicate():
    pack = _pack()
    twin = copy.deepcopy(_rule(pack, "general-min-education"))
    twin.update(key="general-min-education-cycle", layer="cycle")
    pack["rules"].append(twin)
    assert _lint(pack)["ok"] is True


def test_manifest_missing_and_text_missing():
    assert "manifest_missing" in _codes(_lint(_pack(), sources=_sources(manifest=None)))
    assert "text_missing" in _codes(_lint(_pack(), sources=_sources(text=None)))


def test_manifest_invalid():
    assert "manifest_invalid" in _codes(_lint(_pack(), sources=_sources(manifest=b"{not json")))
    assert "manifest_invalid" in _codes(_lint(_pack(), sources=_sources(manifest=b'{"exam_slug": "x"}')))


def test_manifest_mismatch_on_exam_and_year():
    pack = _pack()
    pack["exam_slug"] = "sebi-grade-a"
    pack["cycle"]["year"] = 2025
    errors = [e for e in _lint(pack)["errors"] if e["code"] == "manifest_mismatch"]
    assert {e["path"] for e in errors} == {"exam_slug", "cycle.year"}


def test_page_count_mismatch():
    text = (FIXTURES / "rbi-grade-b-2026.txt").read_bytes() + b"a fourth page\f"
    assert "page_count_mismatch" in _codes(_lint(_pack(), sources=_sources(text=text)))


def test_page_out_of_bounds():
    pack = _pack()
    _rule(pack, "posts-dsim").update(page_start=3, page_end=4)
    assert "page_out_of_bounds" in _codes(_lint(pack))
    pack = _pack()
    _rule(pack, "posts-dsim").update(page_start=3, page_end=2)
    assert "page_out_of_bounds" in _codes(_lint(pack))
    pack = _pack()
    pack["not_modelled"][0]["page"] = 9
    assert "page_out_of_bounds" in _codes(_lint(pack))


@pytest.mark.parametrize("quote", ["only five words are here", " ".join(["word"] * 41)])
def test_evidence_quote_length(quote):
    pack = _pack()
    _rule(pack, "dob-window")["evidence_quote"] = quote
    assert "evidence_quote_length" in _codes(_lint(pack))


def test_evidence_quote_not_found_on_the_cited_page():
    pack = _pack()
    _rule(pack, "dob-window").update(page_start=2, page_end=2)     # the quote is on page 1
    report = _lint(pack)
    err = next(e for e in report["errors"] if e["code"] == "evidence_quote_not_found")
    assert err["path"] == "rules.0.evidence_quote"


def test_evidence_quote_may_span_a_page_break_within_the_cited_range():
    pack = _pack()
    _rule(pack, "dob-window").update(
        page_start=1, page_end=2,
        evidence_quote="not later than 1st April 2005. Relaxation in the upper age limit:")
    assert _lint(pack)["ok"] is True


def test_unknown_stream_key():
    pack = _pack()
    _rule(pack, "posts-dsim")["stream_key"] = "dbs"
    assert "unknown_stream_key" in _codes(_lint(pack))


def test_stream_unresolved_and_offline_warning():
    assert "stream_unresolved" in _codes(_lint(_pack(), known_stream_keys=[]))
    offline = lint_pack(_pack(), sources=_sources())
    assert offline["ok"] is True
    assert [w["code"] for w in offline["warnings"]] == ["stream_unverified"]


def test_not_modelled_reason_missing():
    pack = _pack()
    pack["not_modelled"][0]["reason"] = "   "
    assert "not_modelled_reason_missing" in _codes(_lint(pack))


def test_source_path_must_stay_inside_the_repository():
    pack = _pack()
    pack["source"]["text_path"] = "../outside.txt"
    assert "source_path_invalid" in _codes(lint_pack(pack, known_stream_keys=["general"]))
    assert safe_repo_path(REPO_ROOT, "/etc/passwd") is None
    assert safe_repo_path(REPO_ROOT, "workbench/eligibility") is not None


# ── normalisation ───────────────────────────────────────────────────────────

def test_normalise_unifies_case_dashes_quotes_and_whitespace():
    assert normalise("Grade ‘B’  (DR)\n–\tGeneral") == "grade 'b' (dr) - general"
    assert normalise("“ﬁxed” date") == '"fixed" date'


def test_split_pages_drops_only_the_empty_tail():
    assert split_pages("a\fb\f") == ["a", "b"]
    assert split_pages("a\fb") == ["a", "b"]
    assert split_pages("a\f\fb\f") == ["a", "", "b"]


def test_quote_on_pages_accepts_a_page_map_and_fails_on_a_missing_page():
    pages = {1: "alpha beta", 2: "gamma delta"}
    assert quote_on_pages("Beta  GAMMA", pages, 1, 2) is True
    assert quote_on_pages("gamma", pages, 1, 1) is False
    assert quote_on_pages("gamma", pages, 2, 3) is False


# ── CLI, schema, the repo's packs ───────────────────────────────────────────

def test_cli_exit_code_and_report(capsys, tmp_path):
    assert lint_cli.main([str(PACK_PATH), "--known-streams", "general"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True and len(out["pack_sha256"]) == 64
    bad = _pack()
    bad["rules"][0]["evidence_quote"] = "this quote is not anywhere in the text at all"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    assert lint_cli.main([str(path)]) == 1
    assert json.loads(capsys.readouterr().out)["errors"][0]["code"] == "evidence_quote_not_found"
    (tmp_path / "garbage.json").write_text("{", encoding="utf-8")
    assert lint_cli.main([str(tmp_path / "garbage.json")]) == 1


def test_published_schema_matches_the_models():
    published = json.loads((REPO_ROOT / "docs/architecture/eligibility-pack.schema.json").read_text("utf-8"))
    assert published == pack_json_schema(), (
        "regenerate: python -m app.exam_eligibility.packs.lint --write-schema "
        "../../docs/architecture/eligibility-pack.schema.json")


def test_fixture_pack_validates_against_the_published_schema():
    import jsonschema

    jsonschema.validate(_pack(), pack_json_schema())


_REPO_PACKS = sorted(PACKS_DIR.rglob("*.json")) if PACKS_DIR.is_dir() else []


@pytest.mark.parametrize("path", _REPO_PACKS or [None], ids=lambda p: p.name if p else "no-packs-yet")
def test_every_pack_in_the_repo_lints_clean(path):
    if path is None:
        return
    report = lint_cli.lint_file(path, repo_root=REPO_ROOT)
    assert report["ok"] is True, json.dumps(report["errors"], indent=2)


# ── ELIG-PACK-2: quotes are checked against the server's page text ──────────

def _manifest_without_server_text() -> bytes:
    manifest = json.loads((FIXTURES / "rbi-grade-b-2026.manifest.json").read_text(encoding="utf-8"))
    manifest.pop("server_text_path")
    return json.dumps(manifest).encode("utf-8")


def test_manifest_without_server_text_path_is_an_error_not_a_fallback():
    # The layout text holds every quote, and the server text is even supplied:
    # with no server_text_path in the manifest the pack still fails.
    report = _lint(_pack(), sources=_sources(manifest=_manifest_without_server_text()))
    assert not report["ok"]
    assert _codes(report) == {"server_text_missing"} and len(report["errors"]) == 1
    assert report["errors"][0]["path"] == "manifest.server_text_path"


def test_server_text_file_absent_is_an_error():
    report = _lint(_pack(), sources=_sources(server_text=None))
    assert _codes(report) == {"server_text_missing"} and len(report["errors"]) == 1


def test_server_text_page_count_must_match_manifest():
    server = (FIXTURES / "rbi-grade-b-2026.server.txt").read_text(encoding="utf-8")
    report = _lint(_pack(), sources=_sources(server_text=(server + "extra page\f").encode("utf-8")))
    err = next(e for e in report["errors"] if e["code"] == "page_count_mismatch")
    assert err["path"] == "manifest.server_text_path"


def test_quote_in_layout_text_but_not_in_server_text_fails():
    # The server text words the clause differently: the layout text is no fallback.
    pack = _pack()
    rule = _rule(pack, "attempts-general")
    layout_pages = (FIXTURES / "rbi-grade-b-2026.txt").read_text(encoding="utf-8").split("\f")
    server_pages = (FIXTURES / "rbi-grade-b-2026.server.txt").read_text(encoding="utf-8").split("\f")
    quote = "five years in the case of ex-servicemen including Commissioned Officers"
    layout_pages[rule["page_start"] - 1] += "\nup to a maximum of " + quote + "\n"
    server_pages[rule["page_start"] - 1] += "\nup to a maximum of " + quote.replace("including", "and") + "\n"
    rule["evidence_quote"] = quote
    sources = _sources(text="\f".join(layout_pages).encode("utf-8"),
                       server_text="\f".join(server_pages).encode("utf-8"))
    report = _lint(pack, sources=sources)
    assert _codes(report) == {"evidence_quote_not_found"} and len(report["errors"]) == 1
    assert "server text" in report["errors"][0]["message"]
    # The same clause, copied from the server text, passes.
    rule["evidence_quote"] = quote.replace("including", "and")
    assert _lint(pack, sources=sources)["ok"]
    # pypdf versions space "ex-servicemen" differently: spacing alone never fails a quote.
    rule["evidence_quote"] = quote.replace("including", "and").replace("ex-", "ex -")
    assert _lint(pack, sources=sources)["ok"]


def test_quote_only_in_server_text_passes():
    pack = _pack()
    rule = _rule(pack, "attempts-general")
    server_pages = (FIXTURES / "rbi-grade-b-2026.server.txt").read_text(encoding="utf-8").split("\f")
    server_pages[rule["page_start"] - 1] += "\nOfficers in Grade B (DR) - General Cadre 16 4 9 7 4 40\n"
    rule["evidence_quote"] = "Officers in Grade B (DR) - General Cadre 16 4 9 7 4 40"
    assert _lint(pack, sources=_sources(server_text="\f".join(server_pages).encode("utf-8")))["ok"]


def test_read_sources_follows_the_manifests_server_text_path():
    from app.exam_eligibility.packs.linter import read_sources
    from app.exam_eligibility.packs.models import Pack

    sources, errors = read_sources(Pack.model_validate(_pack()), REPO_ROOT)
    assert not errors
    assert sources.server_text == (FIXTURES / "rbi-grade-b-2026.server.txt").read_bytes()


# ── parity: the linter's page text is the server's page text ────────────────

PARITY_PDF = FIXTURES / "parity-fixture.pdf"


def test_server_text_helper_matches_text_extract_on_a_fixture_pdf():
    """``<year>.server.txt`` is built by ``server_page_texts``; the server
    stores ``text_extract``'s pages in ``document_pages``. Same PDF, same text,
    same answer from ``quote_on_pages``."""
    pytest.importorskip("pypdf", reason="pypdf is not installed: the parity check needs the "
                                        "extractor the server uses")
    import time

    from app.exam_eligibility.packs.server_text import render_server_text, server_page_texts
    from app.exam_eligibility.packs.text import quote_on_pages, split_pages
    from app.library import text_extract

    pdf = PARITY_PDF.read_bytes()
    pdf_pages = text_extract._open_pdf_pages(pdf)
    rows, out_of_time = text_extract._extract_pages(
        pdf_pages, start_page=1, last_page=len(pdf_pages), deadline=time.monotonic() + 60)
    assert not out_of_time
    server = [row["text_content"] for row in rows]
    # A resumed run reopens the PDF and starts mid-document: same text per page.
    resumed, _ = text_extract._extract_pages(
        text_extract._open_pdf_pages(pdf), start_page=2, last_page=3, deadline=time.monotonic() + 60)
    assert [(r["page_number"], r["text_content"]) for r in resumed] == [(2, server[1]), (3, server[2])]

    linter_pages = split_pages(render_server_text(server_page_texts(pdf)))
    assert len(server) == 3 and server[2] == ""        # an empty page keeps its number
    assert linter_pages == server

    quotes = [
        ("must have been born not earlier than 2nd April 1996 and not later than 1st April 2005", 1, 1, True),
        ("Officers in Grade B (DR) - 16 4 9 7 4 40 General Cadre", 1, 1, True),
        # How the row reads in a layout extraction; pypdf puts the wrapped label last.
        ("Officers in Grade B (DR) - General Cadre 16 4 9 7 4 40", 1, 1, False),
        ("minimum 60% marks Right column: in aggregate for the General stream.", 2, 2, True),
        ("minimum 60% marks for the General stream.", 2, 2, False),
        ("and not later than 1st April 2005. Post GEN/UR EWS OBC SC ST Total", 1, 1, True),
        ("General Cadre Candidates who have already appeared six times", 1, 2, True),
        ("General Cadre Candidates who have already appeared six times", 1, 1, False),
    ]
    for quote, start, end, expected in quotes:
        assert quote_on_pages(quote, linter_pages, start, end) is expected, quote
        assert quote_on_pages(quote, server, start, end) is expected, quote


# ── DEPS-PY-1: whitespace-normalised match (pypdf 7 spaces words differently) ──

@pytest.mark.parametrize("quote, page, expected", [
    ("a co -owner of the firm", "He is a co -owner of the firm.", "direct"),
    ("A  CO -OWNER of the firm", "He is a co -owner of the firm.", "direct"),
    ("a co -owner of the firm", "He is a co-owner of the firm.", "whitespace_normalised"),
    ("V olume two", "see Volume\ntwo", "whitespace_normalised"),
    # Only whitespace is forgiven by the second attempt: not case, punctuation or digits.
    ("a CO -owner of the firm", "He is a co-owner of the firm.", None),
    ("a co -owner, of the firm", "He is a co-owner of the firm.", None),
    ("by 5 years only", "by 3 yearsonly", None),
    # A gap between two digits is kept: joining numbers would change them.
    ("Gen eral 5 41", "General 5   41", "whitespace_normalised"),
    ("Gen eral 5 41", "General 54 1", None),
    ("Gen eral 5 41", "General 541", None),
    ("Gen eral 541", "General 5 41", None),
    ("   ", "anything", None),
])
def test_quote_match_reports_how_the_quote_was_found(quote, page, expected):
    assert quote_match(quote, [page], 1, 1) == expected
    assert quote_on_pages(quote, [page], 1, 1) is (expected is not None)


def test_quote_match_ignores_whitespace_across_a_page_break_and_needs_every_page():
    assert quote_match("the co -owner clause", ["the co-", "owner clause"], 1, 2) == "whitespace_normalised"
    assert quote_match("the co -owner clause", {1: "the co-"}, 1, 2) is None


def test_same_text_ignores_whitespace_only():
    assert same_text("Volume two", "V olume  two")
    assert not same_text("Volume two.", "V olume two")
    assert not same_text("5 41", "54 1")


def test_the_source_script_uses_the_servers_pypdf():
    root = Path(__file__).resolve().parents[4]
    pin = re.search(r"^pypdf==(\S+)$", (root / "app/backend/requirements.txt").read_text(encoding="utf-8"), re.M)
    script = (root / "scripts/elig_source.ps1").read_text(encoding="utf-8")
    assert re.search(r'^\$PypdfVersion = "([^"]+)"', script, re.M).group(1) == pin.group(1)
