#!/usr/bin/env python3
"""INV-MOCK-READY-01 — generated-mock readiness census, every exam, every mode.

READ-ONLY operator script. It talks to the deployed backend with the admin
token and calls GET endpoints only; POST / PATCH / PUT / DELETE are refused by
the client itself (``ReadOnlyApi``), so the script cannot write, ever.

Reads, per run:

  exams      GET /api/admin/exam-intelligence-cms/exams                      (paged)
  coverage   GET /api/admin/exam-intelligence-cms/exam-topic-coverage
               ?exam_id=…&reviewer_status=locked&limit=1                     (total only)
  options    GET /api/study/mocks/generated/options?exam_id=…               (what the Mocks page shows)
  readiness  GET /api/admin/exam-intelligence/exams/{id}/mock-readiness
               ?selectable_status=published                                 (per-section structure)

``options`` is the learner endpoint the Mocks page reads, called with the admin
user's own token. Full / short / topic readiness does not depend on the user.
Adaptive does: it reports ``adaptive_cold_start`` until the CALLING user has
answered 30 questions on the exam. The census labels that reason as the admin
user's own history, not the exam's.

``readiness`` is called with ``selectable_status=published``, the status the
generated-mock path uses (``generated_mock_attempt._SELECTABLE_STATUSES``). The
endpoint's default (verified + published) would count a pool the mock never draws.

Scope: every exam with at least one LOCKED coverage row (``--all`` for every
exam; ``--exam SLUG`` repeatable to pick some), every phase of its current cycle
(the phases ``options`` returns), every mode (full, short, adaptive, and topic
per objective section).

Outputs, in ``--out-dir`` (default ``mock_ready_census_out``):

  census.csv  one row per (exam, phase, mode, section); mode rows carry the
              mode's offered flag, reason codes and learner message, section
              rows the section's target / pool / coverage / marking / duration
  census.txt  per exam and phase, each mode's state and learner message; then
              the reason-code tally and every row that shows the generic
              "pattern isn't ready" fallback

MOCK-SIZE-1-FIX1 (X3) — ``--fixed-tests``: the shortfall census for the fixed
topic (10 questions, 3 easy / 4 medium / 3 hard) and subject (25, 8 / 10 / 7)
tests. Same scope, auth and no-write rule. Extra read:

  coverage   GET /api/admin/exam-intelligence-cms/exam-topic-coverage
               ?exam_id=…&reviewer_status=locked                             (paged rows)

and it writes, instead of census.csv / census.txt:

  fixed_tests.csv  one row per (exam, phase, objective section, topic): every
                   topic / microtopic the picker lists (it has ≥ 1 question),
                   plus every topic locked-covered on that section that has
                   none yet (in_picker = no). usable_total / usable_<band> are
                   after the tier rule (TIER-1) and before cooldown;
                   topic_short_by = max(0, 10 − usable_total); mix_short is
                   the per-band gap to 3 / 4 / 3; section_short_by and
                   section_mix_short are the section's gap to 25 and 8 / 10 / 7.
                   A band count includes the other tier whenever the same tier
                   alone is below the size (the draw may then pick any of
                   those rows), so the bands can add up to more than the total.
  fixed_tests.txt  per exam: topics short (topic_short_by > 0) / topics listed,
                   and the questions needed to bring every short topic to 10
                   with a 3 / 4 / 3 mix. Topics that reach 10 (so are offered)
                   but miss the mix are counted on their own line.

Usage (PowerShell, after `. D:\\GovtExamAgent\\Set-CcpToken.ps1; Set-CcpToken`):

  python scripts/mock_ready_census.py
  python scripts/mock_ready_census.py --exam national-nabard-grade-a --exam rbi-grade-b
  python scripts/mock_ready_census.py --fixed-tests
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cov_resect_1 as cr  # noqa: E402  (shared HTTP client, paging, wake)

DEFAULT_BASE = "https://ccp-api-demo.onrender.com"
DEFAULT_OUT = "mock_ready_census_out"
CMS, EI = cr.CMS, cr.EI
OPTIONS = "/api/study/mocks/generated/options"
SELECTABLE_STATUS = "published"      # generated_mock_attempt._SELECTABLE_STATUSES
MIN_PER_SECTION = 30                 # generated_mock_attempt._MIN_PER_SECTION
MIN_LOCKED_COVERAGE = 1              # generated_mock_attempt._MIN_LOCKED_COVERAGE
MODES = ("full", "short", "adaptive")

# The learner wording, mirrored from
# app/frontend/src/pages/study/mocks/GeneratedMockLauncher.jsx (REASON_WORDS,
# FALLBACK_WORDS). A code outside this map shows the fallback.
REASON_WORDS = {
    "pool_below_target": "Not enough practice questions for this mock yet.",
    "thin_mcq_pool": "Not enough practice questions for this mock yet.",
    "selection_below_question_count": "Not enough practice questions for this mock yet.",
    "duration_missing": "The exam's timing for this paper isn't available yet.",
    "marks_missing": "The marking scheme for this paper isn't available yet.",
    "negative_marking_missing": "The marking scheme for this paper isn't available yet.",
    "negative_marking_invalid": "The marking scheme for this paper isn't available yet.",
    "marks_per_question_varies": "Marks vary by question in this paper, so it can't be mocked yet.",
    "mixed_section_unsupported": "This paper mixes written and objective answers, so it can't be mocked here.",
    "needs_10": "Not enough questions on this topic for a topic test yet.",
    "needs_25": "Not enough questions in this subject for a subject test yet.",
    "adaptive_cold_start": "Answer more questions on this exam first (a Short mock is a good start).",
    "adaptive_no_eligible_section": "Not enough questions per topic for this exam yet.",
    "no_locked_coverage": "Not enough practice questions for this mock yet.",
    "no_objective_sections": "This paper has only written answers, so it can't be mocked here.",
}
FALLBACK_WORDS = "This paper's pattern isn't ready for a mock yet."

CSV_FIELDS = [
    "exam_slug", "exam_id", "phase_name", "phase_id", "mode", "row", "offered",
    "reasons", "learner_message", "fallback", "question_count", "time_limit_mins",
    "section_label", "section_id", "target", "usable_pool", "section_reasons",
    "pattern_question_count", "locked_coverage", "verdict", "negative_marking",
    "marks_per_wrong", "duration_source", "missing_structure",
]


class ReadOnlyApi(cr.Api):
    """The shared client with every write verb refused."""

    def _call(self, method: str, path: str, params: dict | None = None, body: Any = None) -> Any:
        if method != "GET":
            raise cr.Stop(f"mock_ready_census is read-only: refused {method} {path}")
        return super()._call(method, path, params, body)

    def post(self, path: str, body: Any) -> Any:  # pragma: no cover - guarded by _call
        raise cr.Stop(f"mock_ready_census is read-only: refused POST {path}")

    def patch(self, path: str, body: Any) -> Any:  # pragma: no cover - guarded by _call
        raise cr.Stop(f"mock_ready_census is read-only: refused PATCH {path}")


# ── Pure helpers ──────────────────────────────────────────────────────────


def learner_messages(reasons: list[str], message: str | None = None) -> list[str]:
    """What the Mocks page shows for a non-ready card (ModeCard: an explicit
    ``message`` wins, else ``reasonWords(reasons)``)."""
    if message:
        return [message]
    out: list[str] = []
    for code in reasons or []:
        words = REASON_WORDS.get(code, FALLBACK_WORDS)
        if words not in out:
            out.append(words)
    return out


def unmapped(reasons: list[str]) -> list[str]:
    return [r for r in reasons or [] if r not in REASON_WORDS]


def _join(values) -> str:
    return ";".join(str(v) for v in values or [])


def _section_index(readiness: dict, phase_id: str) -> dict:
    """``{section_id: {structure…, verdict…}}`` for one phase of the readiness report."""
    for ph in (readiness or {}).get("phases") or []:
        if ph.get("exam_phase_id") != phase_id:
            continue
        out: dict = {}
        for s in (ph.get("section_structure") or {}).get("sections") or []:
            out.setdefault(s.get("section_id"), {}).update({"structure": s})
        for v in (ph.get("readiness_verdict") or {}).get("sections") or []:
            out.setdefault(v.get("section_id"), {}).update({"verdict": v})
        return out
    return {}


def _section_fields(info: dict | None) -> dict:
    st = (info or {}).get("structure") or {}
    vd = (info or {}).get("verdict") or {}
    neg = st.get("negative_marking")
    if neg in (None, "", {}):
        neg = st.get("phase_negative_marking")
    return {
        "pattern_question_count": st.get("question_count"),
        "locked_coverage": vd.get("locked_coverage"),
        "verdict": vd.get("verdict"),
        "negative_marking": "" if neg in (None, "", {}) else str(neg),
        "marks_per_wrong": vd.get("marks_per_wrong"),
        "duration_source": st.get("duration_source") or "",
        "missing_structure": _join(st.get("missing")),
    }


def census_rows(exam: dict, options: dict, readiness: dict) -> list[dict]:
    """Every CSV row for one exam (pure: no I/O)."""
    base = {"exam_slug": exam.get("slug"), "exam_id": exam.get("id")}
    rows: list[dict] = []
    if options.get("retired"):
        return [{**base, "mode": "-", "row": "exam", "offered": False, "reasons": "exam_retired",
                 "learner_message": "(no Mocks card: exam retired)", "fallback": False}]
    phases = options.get("phases") or []
    if not phases:
        return [{**base, "mode": "-", "row": "exam", "offered": False,
                 "reasons": "no_phases_in_current_cycle",
                 "learner_message": "(no Mocks card: no phase in the current cycle)", "fallback": False}]
    for ph in phases:
        pid = ph.get("phase_id")
        pbase = {**base, "phase_name": ph.get("phase_name"), "phase_id": pid}
        index = _section_index(readiness, pid)
        labels = {s.get("section_id"): s.get("label") for s in ph.get("topic_sections") or []}
        for mode in MODES:
            opt = (ph.get("modes") or {}).get(mode)
            if opt is None:
                continue
            reasons = list(opt.get("reasons") or [])
            offered = bool(opt.get("ready"))
            msgs = [] if offered else learner_messages(reasons, opt.get("message"))
            if mode == "adaptive" and "adaptive_cold_start" in reasons:
                msgs = [m + " [admin user's own history]" for m in msgs]
            rows.append({
                **pbase, "mode": mode, "row": "mode", "offered": offered,
                "reasons": _join(reasons), "learner_message": " | ".join(msgs),
                "fallback": (not offered) and not opt.get("message") and bool(unmapped(reasons)),
                "question_count": opt.get("question_count"),
                "time_limit_mins": opt.get("time_limit_mins"),
            })
            for st in opt.get("sections") or []:
                sid = st.get("section_id")
                rows.append({
                    **pbase, "mode": mode, "row": "section", "section_id": sid,
                    "section_label": st.get("section_label") or labels.get(sid)
                    or ((index.get(sid) or {}).get("structure") or {}).get("section_label"),
                    "target": st.get("target"), "usable_pool": st.get("usable"),
                    "section_reasons": _join(st.get("reasons")),
                    **_section_fields(index.get(sid)),
                })
        for ts in ph.get("topic_sections") or []:
            sid = ts.get("section_id")
            # MOCK-SIZE-1: the section row is the 25-question subject test.
            st = ts.get("subject_test") or {}
            reasons = list(st.get("reasons") or ts.get("reasons") or [])
            offered = bool(st.get("ready"))
            rows.append({
                **pbase, "mode": "topic", "row": "section", "offered": offered,
                "reasons": _join(reasons),
                "learner_message": "" if offered else " | ".join(learner_messages(reasons)),
                "fallback": (not offered) and bool(unmapped(reasons)),
                "question_count": st.get("question_count"),
                "section_id": sid, "section_label": ts.get("label"),
                "usable_pool": st.get("available"), "section_reasons": _join(reasons),
                **_section_fields(index.get(sid)),
            })
    return rows


def summary_lines(rows: list[dict]) -> list[str]:
    """census.txt (pure)."""
    lines: list[str] = ["INV-MOCK-READY-01 mock readiness census", ""]
    by_exam: dict = {}
    for r in rows:
        by_exam.setdefault(r.get("exam_slug"), []).append(r)
    for slug, rs in by_exam.items():
        lines.append(f"== {slug}")
        for r in rs:
            if r.get("row") == "exam":
                lines.append(f"   {r['reasons']}: {r['learner_message']}")
                continue
            if r.get("row") == "mode" or r.get("mode") == "topic":
                where = r.get("phase_name") or ""
                what = r["mode"] if r["mode"] != "topic" else f"topic · {r.get('section_label')}"
                state = "READY" if r.get("offered") else "NOT AVAILABLE"
                size = ""
                if r["mode"] != "topic":
                    size = f" ({r.get('question_count')} q · {r.get('time_limit_mins')} min)"
                tail = "" if r.get("offered") else f" — {r.get('learner_message')} [{r.get('reasons')}]"
                lines.append(f"   {where} · {what}: {state}{size}{tail}")
        lines.append("")
    tally = Counter()
    for r in rows:
        if r.get("row") in ("mode", "exam") or r.get("mode") == "topic":
            for code in (r.get("reasons") or "").split(";"):
                if code:
                    tally[(r.get("mode"), code)] += 1
    lines.append("== reason codes (mode, code): rows")
    for (mode, code), n in sorted(tally.items()):
        flag = "" if code in REASON_WORDS else "   <- no learner wording: shows the fallback"
        lines.append(f"   {mode:9} {code:32} {n}{flag}")
    lines.append("")
    lines.append(f"== rows showing the fallback \"{FALLBACK_WORDS}\"")
    hits = [r for r in rows if r.get("fallback")]
    for r in hits:
        lines.append(
            f"   {r.get('exam_slug')} · {r.get('phase_name')} · {r.get('mode')}"
            f"{' · ' + str(r.get('section_label')) if r.get('mode') == 'topic' else ''}:"
            f" {_join(unmapped((r.get('reasons') or '').split(';')))}"
        )
    if not hits:
        lines.append("   none")
    return lines


# ── MOCK-SIZE-1-FIX1 (X3): fixed-test shortfall ──────────────────────────

BANDS = ("easy", "medium", "hard")
TOPIC_SIZE, SUBJECT_SIZE = 10, 25
TOPIC_MIX = {"easy": 3, "medium": 4, "hard": 3}
SUBJECT_MIX = {"easy": 8, "medium": 10, "hard": 7}
FIXED_FIELDS = [
    "exam_slug", "phase_name", "phase_id", "section_label", "section_id",
    "topic", "topic_id", "in_picker",
    "usable_total", "usable_easy", "usable_medium", "usable_hard",
    "topic_short_by", "mix_short",
    "section_usable_total", "section_usable_easy", "section_usable_medium", "section_usable_hard",
    "section_short_by", "section_mix_short",
]


def band_gaps(by_band: dict | None, mix: dict) -> dict:
    """``{band: max(0, target − usable)}`` for the bands that are short."""
    by_band = by_band or {}
    return {b: mix[b] - int(by_band.get(b) or 0) for b in BANDS if int(by_band.get(b) or 0) < mix[b]}


def _gap_text(gaps: dict) -> str:
    return ";".join(f"{b}:{n}" for b, n in gaps.items())


def fill_needed(usable_total: int, by_band: dict | None, size: int, mix: dict) -> int:
    """Questions to add so the test reaches ``size`` AND its mix: the larger of
    the size gap and the summed band gaps."""
    return max(max(0, size - usable_total), sum(band_gaps(by_band, mix).values()))


def _fixed_index(readiness: dict, phase_id: str) -> dict:
    for ph in (readiness or {}).get("phases") or []:
        if ph.get("exam_phase_id") == phase_id:
            return {f.get("section_id"): f for f in ph.get("fixed_tests") or []}
    return {}


def fixed_test_rows(exam: dict, options: dict, readiness: dict, coverage: list[dict]) -> list[dict]:
    rows: list[dict] = []
    covered: dict = {}
    for c in coverage or []:
        if c.get("section_id") and c.get("topic_id"):
            covered.setdefault((c.get("exam_phase_id"), c.get("section_id")), []).append(str(c["topic_id"]))
    for ph in options.get("phases") or []:
        pid = ph.get("phase_id")
        fixed = _fixed_index(readiness, pid)
        for ts in ph.get("topic_sections") or []:
            sid = ts.get("section_id")
            f = fixed.get(sid) or {}
            subj = f.get("subject_25") or {}
            s_total = int(subj.get("available") or (ts.get("subject_test") or {}).get("available") or 0)
            s_bands = subj.get("by_band") or {}
            base = {
                "exam_slug": exam.get("slug"), "phase_name": ph.get("phase_name"), "phase_id": pid,
                "section_label": ts.get("label"), "section_id": sid,
                "section_usable_total": s_total,
                **{f"section_usable_{b}": int(s_bands.get(b) or 0) for b in BANDS},
                "section_short_by": max(0, SUBJECT_SIZE - s_total),
                "section_mix_short": _gap_text(band_gaps(s_bands, SUBJECT_MIX)),
            }
            node = {str(t.get("topic_id")): t for t in f.get("topic_10") or []}
            listed = [(str(t.get("id")), t.get("name"), True) for t in ts.get("topics") or []]
            seen = {tid for tid, _, _ in listed}
            for tid in dict.fromkeys(covered.get((pid, sid), [])):
                if tid not in seen:
                    listed.append((tid, None, False))
                    seen.add(tid)
            if not listed:
                rows.append({**base, "topic": "", "topic_id": "", "in_picker": ""})
                continue
            for tid, name, in_picker in listed:
                t = node.get(tid) or {}
                total = int(t.get("available") or 0)
                bands = t.get("by_band") or {}
                rows.append({
                    **base, "topic": name or "", "topic_id": tid, "in_picker": "yes" if in_picker else "no",
                    "usable_total": total,
                    **{f"usable_{b}": int(bands.get(b) or 0) for b in BANDS},
                    "topic_short_by": max(0, TOPIC_SIZE - total),
                    "mix_short": _gap_text(band_gaps(bands, TOPIC_MIX)),
                    "_fill": fill_needed(total, bands, TOPIC_SIZE, TOPIC_MIX),
                })
    return rows


def fixed_summary_lines(rows: list[dict]) -> list[str]:
    lines = ["MOCK-SIZE-1-FIX1 fixed-test shortfall census", "",
             "Per exam: topics with fewer than 10 usable questions, and the questions",
             "needed to fill every one of them to 10 at 3/4/3 (tier rule applied, cooldown",
             "not). Sections short of the 25-question test or its 8/10/7 mix follow.", ""]
    by_exam: dict = {}
    for r in rows:
        by_exam.setdefault(r.get("exam_slug"), []).append(r)
    for slug, rs in by_exam.items():
        topics = [r for r in rs if r.get("topic_id")]
        short = [r for r in topics if r.get("topic_short_by")]
        need = sum(int(r.get("_fill") or 0) for r in short)
        off_mix = [r for r in topics if not r.get("topic_short_by") and r.get("mix_short")]
        lines.append(f"== {slug}")
        lines.append(f"   topics short: {len(short)} / {len(topics)}"
                     f" (not in the picker yet: {sum(1 for r in topics if r.get('in_picker') == 'no')})")
        lines.append(f"   questions needed to fill every short topic to 10 at 3/4/3: {need}")
        if off_mix:
            lines.append(f"   topics with 10+ that miss the 3/4/3 mix: {len(off_mix)}"
                         f" (questions needed: {sum(int(r.get('_fill') or 0) for r in off_mix)})")
        sections = {}
        for r in rs:
            sections.setdefault((r.get("phase_name"), r.get("section_label")), r)
        for (phase, label), r in sections.items():
            if r.get("section_short_by") or r.get("section_mix_short"):
                lines.append(f"   section {phase} · {label}: {r.get('section_usable_total')} usable,"
                             f" short by {r.get('section_short_by')}"
                             f"{' · mix ' + r['section_mix_short'] if r.get('section_mix_short') else ''}")
        lines.append("")
    if not by_exam:
        lines.append("no exams")
    return lines


def locked_coverage_rows(api, exam_id: str) -> list[dict]:
    return api.offset_pages(f"{CMS}/exam-topic-coverage",
                            {"exam_id": exam_id, "reviewer_status": "locked"})


def run_fixed_tests(api, *, slugs: list[str], every: bool, log=print) -> list[dict]:
    rows: list[dict] = []
    for exam in select_exams(api, slugs=slugs, every=every, log=log):
        log(f"· {exam.get('slug')}")
        options = api.get(OPTIONS, {"exam_id": exam["id"]}) or {}
        readiness = api.get(
            f"{EI}/exams/{exam['id']}/mock-readiness",
            {"selectable_status": SELECTABLE_STATUS, "min_per_section": MIN_PER_SECTION,
             "min_locked_coverage": MIN_LOCKED_COVERAGE},
        ) or {}
        rows.extend(fixed_test_rows(exam, options, readiness, locked_coverage_rows(api, exam["id"])))
    return rows


def write_fixed_outputs(rows: list[dict], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path, txt_path = out_dir / "fixed_tests.csv", out_dir / "fixed_tests.txt"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIXED_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    txt_path.write_text("\n".join(fixed_summary_lines(rows)) + "\n", encoding="utf-8")
    return csv_path, txt_path


# ── Live reads ────────────────────────────────────────────────────────────


def locked_coverage_total(api, exam_id: str) -> int:
    page = api.get(f"{CMS}/exam-topic-coverage",
                   {"exam_id": exam_id, "reviewer_status": "locked", "limit": 1, "offset": 0}) or {}
    return int(page.get("total") or 0)


def select_exams(api, *, slugs: list[str], every: bool, log=print) -> list[dict]:
    exams = sorted(api.offset_pages(f"{CMS}/exams"), key=lambda e: str(e.get("slug")))
    if slugs:
        by_slug = {e.get("slug"): e for e in exams}
        missing = [s for s in slugs if s not in by_slug]
        if missing:
            raise cr.Stop(f"exam slug(s) not found: {missing}")
        return [by_slug[s] for s in slugs]
    if every:
        return exams
    picked = []
    for e in exams:
        n = locked_coverage_total(api, e["id"])
        if n:
            picked.append(e)
    log(f"· {len(picked)} of {len(exams)} exams have locked coverage")
    return picked


def run(api, *, slugs: list[str], every: bool, log=print) -> list[dict]:
    rows: list[dict] = []
    for exam in select_exams(api, slugs=slugs, every=every, log=log):
        log(f"· {exam.get('slug')}")
        options = api.get(OPTIONS, {"exam_id": exam["id"]}) or {}
        readiness = api.get(
            f"{EI}/exams/{exam['id']}/mock-readiness",
            {"selectable_status": SELECTABLE_STATUS, "min_per_section": MIN_PER_SECTION,
             "min_locked_coverage": MIN_LOCKED_COVERAGE},
        ) or {}
        rows.extend(census_rows(exam, options, readiness))
    return rows


def write_outputs(rows: list[dict], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path, txt_path = out_dir / "census.csv", out_dir / "census.txt"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    txt_path.write_text("\n".join(summary_lines(rows)) + "\n", encoding="utf-8")
    return csv_path, txt_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--base", default=os.environ.get("CCP_API_BASE") or DEFAULT_BASE)
    ap.add_argument("--out-dir", default=DEFAULT_OUT)
    ap.add_argument("--exam", action="append", default=[], help="exam slug (repeatable)")
    ap.add_argument("--all", action="store_true", help="every exam, not only those with locked coverage")
    ap.add_argument("--fixed-tests", action="store_true",
                    help="write the fixed topic (10) / subject (25) shortfall census instead")
    args = ap.parse_args(argv)
    token = os.environ.get("CCP_ADMIN_JWT")
    if not token:
        print("CCP_ADMIN_JWT is not set — run Set-CcpToken first.", file=sys.stderr)
        return 2
    api = ReadOnlyApi(args.base, token)
    try:
        api.wake()
        if args.fixed_tests:
            rows = run_fixed_tests(api, slugs=args.exam, every=args.all)
        else:
            rows = run(api, slugs=args.exam, every=args.all)
    except cr.Stop as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 1
    writer = write_fixed_outputs if args.fixed_tests else write_outputs
    csv_path, txt_path = writer(rows, Path(args.out_dir))
    print(f"wrote {csv_path} and {txt_path} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
