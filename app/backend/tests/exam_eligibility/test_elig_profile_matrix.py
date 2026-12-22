"""ELIG-TEST-1 — the 54-profile candidate matrix against every pack.

Every pack under ``workbench/eligibility/packs`` × every stream (the stream-less
exam for UPSC) × every matrix profile (``_profile_matrix``). For each case the
age window is read from the requirements functions for that profile
(:func:`requirements._sections` — the same pieces the verdict uses), and the
four date-of-birth edges are judged: one day before the earliest allowed DOB,
on it, on the latest allowed DOB, one day after. Education is set to pass
(100 % on the first path of the stream's own qualification tree) so the edges
isolate age.

"Posts reserved in this stream" comes from the pack's ``reserved_posts`` row
for the stream; a profile whose matrix flag disagrees is skipped for that
stream. Where a stream publishes no ``reserved_posts`` the flag is not an input
anywhere, so the "no" twin is skipped as a duplicate of the "yes" twin.

Invariants (independent of each pack's numbers):

  I1  OBC creamy layer never gets OBC relaxation, OBC marks or OBC attempts
      (behaves as UR).
  I2  A relaxation marked ``requires_reserved_posts`` is never applied in a
      stream with zero posts for that category.
  I3  A PwBD total never exceeds the pack's stated value for that category;
      PwBD is never worse than the same category without PwBD.
  I4  A missing category never yields eligible when the outcome depends on it.
  I5  The four DOB edges give fail / pass / pass / fail exactly. ELIG-FIX-3: the
      first edge is ``conditional`` instead when a relaxation the profile cannot
      settle (an unchecked ``other`` row, a gender row with no gender) would
      cover it; the age reason then names that relaxation.
  I6  For each marks scope, the lowest applicable percentage wins and is never
      applied to a category it does not name.
  I7  A stream with no qualification rule never returns eligible.

In-memory only: packs become stub rows (``_pack_harness``); no network, no
database, and neither the packs nor the engine are changed. A case that fails
on a current pack is listed in ``FINDINGS`` and marked ``xfail`` (strict).
"""
from __future__ import annotations

import functools
from datetime import date, timedelta
from typing import Any

import pytest

from app.exam_eligibility import cycle_semantics as cs
from app.exam_eligibility import evaluator as ev
from app.exam_eligibility import public_rules, requirements
from tests.exam_eligibility._pack_harness import USER, ed, load_pack, pack_db, pack_ids
from tests.exam_eligibility._profile_matrix import COLUMNS, MATRIX, read_csv
from tests.persona_questions._stub import SBStub

_CATEGORY = {"UR": "general", "EWS": "ews", "OBC": "obc", "SC": "sc", "ST": "st"}
_RESERVED_KEY = {"general": "ur", "ews": "ews", "obc": "obc", "sc": "sc", "st": "st"}
#: Gujarat's name for the OBC class.
_STATE_CATEGORY = {"obc": "sebc"}
#: The engine's qualification rule types, restated so I7 does not lean on the engine.
_QUALIFICATION_TYPES = {"education_min_level", "discipline", "min_percentage", "certification",
                        "qualification_combination"}
_FAIL, _PASS, _CONDITIONAL = "not_eligible", "eligible", "conditional"


# ── packs ───────────────────────────────────────────────────────────────────

@functools.lru_cache(maxsize=None)
def _ctx(pack_id: str) -> requirements._Ctx:  # noqa: SLF001
    pack = load_pack(pack_id)
    data = public_rules.load_verified(SBStub(pack_db(pack)), pack["exam_slug"])
    assert data is not None, pack_id
    return requirements._Ctx(data)  # noqa: SLF001


def _stream(pack_id: str, key: str | None) -> dict[str, Any] | None:
    if key is None:
        return None
    return next(s for s in _ctx(pack_id).streams if s["stream_key"] == key)


def _stream_keys(pack: dict[str, Any]) -> list[str | None]:
    return [s["stream_key"] for s in pack["streams"]] or [None]


def _pack_reserved(pack: dict[str, Any], key: str | None) -> dict[str, Any] | None:
    """The pack's own ``reserved_posts`` for one stream (stream row over cycle-wide)."""
    rows = [r for r in pack["rules"] if r["rule_type"] == "reserved_posts"
            and r.get("stream_key") in (key, None) and not (r.get("value_json") or {}).get("region")]
    rows.sort(key=lambda r: r.get("stream_key") is None)
    return rows[0]["value_json"] if rows else None


@functools.lru_cache(maxsize=None)
def _rules(pack_id: str, key: str | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """``(merged cycle rules, semantic, legacy)`` for one stream."""
    ctx = _ctx(pack_id)
    crules, baseline = ctx.rules_for(_stream(pack_id, key))
    semantic, legacy = cs.split_rules(crules, baseline) if crules else ([], list(baseline))
    return crules, semantic, legacy


# ── the aspirant ────────────────────────────────────────────────────────────

def _passing_education(pack_id: str, key: str | None) -> tuple[list[dict[str, Any]], list[str]]:
    """Records (100 %) and certifications that satisfy the first path of the
    stream's unrelaxed (``all``) qualification tree."""
    _, _, legacy = _rules(pack_id, key)
    combo = ev._pick_rule(legacy, "qualification_combination", ["all"])  # noqa: SLF001
    alts = requirements._conjunctions(combo["value_json"]) if combo else None  # noqa: SLF001
    alt = (alts or [[]])[0]
    levels = [a["value_text"] for a in alt if a.get("rule_type") == "education_min_level"]
    level_rule = ev._pick_rule(legacy, "education_min_level", ["all"])  # noqa: SLF001
    if not levels:
        levels = [level_rule["value_text"]] if level_rule else ["post_graduation"]
    discs = [(a.get("any_of") or [a])[0]["value_text"] for a in alt if a.get("rule_type") == "discipline"]
    certs = [(a.get("any_of") or [a])[0]["value_text"] for a in alt if a.get("rule_type") == "certification"]
    subject = discs[0] if discs else "Commerce"
    records = [ed(level, subject, subject, marks=(100, 100), duration=5, declared="2015-06-30")
               for level in levels]
    return records, certs


def _experience(pack_id: str, key: str | None) -> list[dict[str, Any]]:
    """Records that meet each knockout ``experience_requirement`` of the stream."""
    _, semantic, _ = _rules(pack_id, key)
    out = []
    for r in semantic:
        v = r.get("value_json") or {}
        if r.get("rule_type") != "experience_requirement" or v.get("kind") == "desirable":
            continue
        out.append({
            "user_id": USER, "experience_type": (v.get("experience_types") or ["other"])[0],
            "role_level": (v.get("role_levels") or ["officer"])[0], "employment_basis": "regular",
            "organisation_kind": (v.get("organisation_kinds") or ["government"])[0],
            "start_date": "2000-01-01", "end_date": v.get("reckoned_on") or "2025-01-01",
            "years_experience": None,
        })
    return out


def _pwd_type(pack_id: str, key: str | None) -> str:
    """A disability type the stream lists as suitable (any type when it lists none)."""
    _, semantic, _ = _rules(pack_id, key)
    row = next((r for r in semantic if r.get("rule_type") == "pwbd_suitability"), None)
    suitable = list((row or {}).get("value_json", {}).get("suitable") or [])
    return next((c for c in suitable if len(c) > 1), suitable[0] if suitable else "OL")


@functools.lru_cache(maxsize=None)
def _loaded(pack_id: str, key: str | None) -> dict[str, Any]:
    """The stream's passing aspirant, through the real ``_load_user_profile``
    (education, experience, certifications, nationality, a suitable PwBD type)."""
    records, certs = _passing_education(pack_id, key)
    db = {
        "profiles": [{
            "id": USER, "date_of_birth": None, "dob": None, "category": "general",
            "pwbd_status": "yes", "nationality": None, "nationality_status": "indian_citizen",
            "gender": "male", "ex_serviceman": False, "govt_employee": False, "domicile_state": None,
            "marital_status": "unmarried",
        }],
        "aspirant_reservations": [{
            "user_id": USER, "category": "general", "sub_category": None,
            "pwbd_disability_type": _pwd_type(pack_id, key), "esm_service_years": None, "esm_release_mode": None,
        }],
        "aspirant_education": records,
        "aspirant_experience": _experience(pack_id, key),
        "aspirant_certifications": [{"user_id": USER, "certification_name": c, "is_active": True}
                                    for c in certs],
    }
    profile = ev._load_user_profile(SBStub(db), USER)  # noqa: SLF001
    profile["attempts_used"] = 0
    return profile


#: The profile fields a matrix row sets. ``_load_user_profile`` copies each
#: straight from ``profiles`` / ``aspirant_reservations``, so they are laid
#: over the stream's loaded aspirant rather than reloaded per row.
Who = tuple  # (category | None, sub_category | None, pwbd: bool, gender)


def _who(profile_id: str) -> Who:
    row = next(r for r in MATRIX if r["profile_id"] == profile_id)
    sub = row["obc_ncl_status"] if row["obc_ncl_status"] != "n/a" else None
    return (_CATEGORY[row["category_claimed"]], sub, row["pwbd"] == "yes", row["gender"])


@functools.lru_cache(maxsize=None)
def _scheme_state(pack_id: str) -> str | None:
    """The home state of a cycle with a state category scheme, else ``None``."""
    v = next((r.get("value_json") or {} for r in load_pack(pack_id)["rules"]
              if r["rule_type"] == "category_scheme"), {})
    return v.get("state_code") if v.get("scheme") == "state" else None


@functools.lru_cache(maxsize=None)
def _person(pack_id: str, key: str | None, who: Who) -> dict[str, Any]:
    category, sub, pwbd, gender = who
    out = dict(_loaded(pack_id, key))
    out.update(gender=gender, pwbd_status="yes" if pwbd else "none")
    state = _scheme_state(pack_id)
    if state:
        # A state category scheme (D20): the matrix category is the home-state
        # one, else every verdict stops at "add your domicile state".
        out.update(domicile_state=state, state_category=(
            "general" if sub == "creamy_layer" else _STATE_CATEGORY.get(category, category)))
    for field, value in (("category", category), ("sub_category", sub)):
        if value is None:
            out.pop(field, None)
        else:
            out[field] = value
    if not pwbd:
        out.pop("pwbd_disability_type", None)
    return out


def _dob(profile: dict[str, Any], dob: date | str) -> dict[str, Any]:
    return {**profile, "date_of_birth": dob if isinstance(dob, str) else dob.isoformat()}


# ── what the endpoint functions say ─────────────────────────────────────────

@functools.lru_cache(maxsize=None)
def _sections(pack_id: str, key: str | None, who: Who) -> dict[str, Any]:
    """Age window, qualification paths, attempts and posts for one aspirant
    (no date of birth needed), from the requirements endpoint's own builder."""
    return requirements._sections(_ctx(pack_id), _stream(pack_id, key), _person(pack_id, key, who))  # noqa: SLF001


def _age_status(pack_id: str, key: str | None, profile: dict[str, Any]) -> str | None:
    ctx = _ctx(pack_id)
    _, semantic, _ = _rules(pack_id, key)
    stream = _stream(pack_id, key)
    age = cs.evaluate_age(semantic, profile, basis=ctx.basis, cycle=ctx.cycle,
                          stream_name=stream.get("name") if stream else None)
    return (age or {}).get("status")


def _pending_first_edge(pack_id: str, key: str | None, profile: dict[str, Any], edge: date) -> str:
    """ELIG-FIX-3: what the day before the earliest allowed DOB should give —
    ``conditional`` when a relaxation the profile cannot settle would reach it."""
    ctx = _ctx(pack_id)
    _, semantic, _ = _rules(pack_id, key)
    stream = _stream(pack_id, key)
    req = cs.age_requirement(semantic, _dob(profile, edge), basis=ctx.basis, cycle=ctx.cycle,
                             stream_name=stream.get("name") if stream else None)
    lower = ((req or {}).get("relaxation") or {}).get("pending_lower")
    return _CONDITIONAL if lower is not None and edge >= lower else _FAIL


def _verdict(pack_id: str, key: str | None, profile: dict[str, Any]) -> dict[str, Any]:
    return _ctx(pack_id).judge(_stream(pack_id, key), profile)


def _paths(sections: dict[str, Any]) -> dict[tuple, dict[str, Any]]:
    return {(p["level"], tuple(p["disciplines"]), tuple(p["certifications"])): p
            for p in sections["education"]["paths"]}


def _num(pct: str | None) -> float | None:
    return float(pct) if pct is not None else None


def _attempts(sections: dict[str, Any]) -> float | None:
    att = sections["attempts"]
    if not att or not att["known"]:
        return None
    return float("inf") if att["unlimited"] else float(att["limit"])


def _iso(d: date) -> str:
    return d.isoformat()


# ── the invariants ──────────────────────────────────────────────────────────

@functools.lru_cache(maxsize=None)
def _reserved(pack_id: str, key: str | None) -> dict[str, Any] | None:
    return _pack_reserved(load_pack(pack_id), key)


def check(pack_id: str, key: str | None, profile_id: str) -> list[tuple[str, str, str]]:
    """Every invariant violation for one case: ``[(invariant, expected, actual)]``."""
    who = _who(profile_id)
    category, sub, pwbd, gender = who
    creamy = sub == "creamy_layer"
    effective = "general" if creamy else category
    ur_who: Who = ("general", None, pwbd, gender)          # same PwBD status, category UR
    plain_who: Who = (category, sub, False, gender)        # same category, no PwBD
    base = _person(pack_id, key, who)
    sec = _sections(pack_id, key, who)
    crules, _semantic, legacy = _rules(pack_id, key)
    reserved = _reserved(pack_id, key)
    out: list[tuple[str, str, str]] = []

    age = sec["age"]
    if age is not None:
        earliest = date.fromisoformat(age["born_on_or_after"])
        latest = date.fromisoformat(age["born_on_or_before"])
        edges = [earliest - timedelta(days=1), earliest, latest, latest + timedelta(days=1)]

        # I5 — the four edges, on the age component and on the whole verdict.
        # ELIG-FIX-3: below the firm bound, a pending relaxation that covers
        # the date gives conditional, never not_eligible.
        first = _pending_first_edge(pack_id, key, base, edges[0])
        expected = [first, _PASS, _PASS, _FAIL]
        statuses = [_age_status(pack_id, key, _dob(base, d)) for d in edges]
        if statuses != expected:
            out.append(("I5", f"age {expected} at {[_iso(d) for d in edges]}",
                        f"age {statuses}"))
        for d, want in ((edges[0], first), (edges[3], _FAIL)):
            v = _verdict(pack_id, key, _dob(base, d))
            # A pending age is conditional at most: another component (a
            # gender-restricted stream, a qualification) may still fail it.
            ok = {_CONDITIONAL, _FAIL} if want == _CONDITIONAL else {want}
            if v["status"] not in ok:
                out.append(("I5", f"verdict {want} at {_iso(d)}", f"verdict {v['status']}"))
            if v["status"] == _CONDITIONAL and want == _CONDITIONAL and not any(
                    "relaxation" in r for r in v.get("reasons") or []):
                out.append(("I5", f"a reason naming the pending relaxation at {_iso(d)}",
                            str(v.get("reasons"))))
        for d in (edges[1], edges[2]):
            v = _verdict(pack_id, key, _dob(base, d))
            age_reasons = [r for r in v.get("reasons") or [] if r.startswith("Age:")]
            if age_reasons:
                out.append(("I5", f"no age reason at {_iso(d)}", age_reasons[0]))

        # I2 — a reserved-posts relaxation needs posts for its own category.
        rule_by_key = {r.get("id"): r for r in crules}
        for item in age["applied"]:
            rule = rule_by_key.get((item.get("source") or {}).get("rule_id")) or {}
            v = rule.get("value_json") or {}
            if not v.get("requires_reserved_posts") or reserved is None:
                continue
            rkey = "pwbd" if v.get("kind") == "pwbd" else _RESERVED_KEY.get(v.get("category") or effective)
            if int(reserved.get(rkey) or 0) == 0:
                out.append(("I2", f"{item['label']} relaxation not applied ({rkey} posts = 0)",
                            f"applied: {item['years']} years"))

        # I3 — PwBD cap for the category, and never worse than without PwBD.
        relax = [r.get("value_json") or {} for r in crules if r.get("rule_type") == "age_relaxation"]
        if pwbd:
            pw = [v for v in relax if v.get("kind") == "pwbd"]
            pw_row = next((v for v in pw if v.get("category") == effective), None) or next(
                (v for v in pw if v.get("category") is None), None)
            cat_years = max([int(v.get("years") or 0) for v in relax
                             if v.get("kind") == "category" and v.get("category") == effective] or [0])
            cap = max(int((pw_row or {}).get("years") or 0), cat_years)
            for v in relax:  # a women's relaxation is stated separately from the PwBD one
                if v.get("kind") == "gender" and gender in (v.get("genders") or []):
                    add = int(v.get("years") or 0)
                    cap = cap + add if v.get("cumulative_with_category") else max(cap, add)
            if (age["relaxation_years"] or 0) > cap:
                out.append(("I3", f"PwBD total <= {cap} years (stated for {effective})",
                            f"{age['relaxation_years']} years"))
            plain = _sections(pack_id, key, plain_who)["age"]
            if plain and plain["born_on_or_after"] < age["born_on_or_after"]:
                out.append(("I3", f"PwBD earliest DOB <= non-PwBD {plain['born_on_or_after']}",
                            f"PwBD earliest DOB {age['born_on_or_after']}"))

        ur_age = _sections(pack_id, key, ur_who)["age"]
        # I1 — creamy layer behaves as UR.
        if creamy and ur_age["born_on_or_after"] != age["born_on_or_after"]:
            out.append(("I1", f"UR earliest DOB {ur_age['born_on_or_after']}",
                        f"earliest DOB {age['born_on_or_after']} "
                        f"({', '.join(a['label'] for a in age['applied']) or 'no relaxation'})"))

        # I4 — a missing category never yields eligible where category decides.
        if ur_age["born_on_or_after"] > age["born_on_or_after"]:
            v = _verdict(pack_id, key, _dob(_person(pack_id, key, (None, None, pwbd, gender)), earliest))
            if v["status"] == _PASS:
                out.append(("I4", f"not eligible without a category at {_iso(earliest)}", "eligible"))

    # I6 — marks: the row applied names this aspirant, and the lowest applicable wins.
    paths = _paths(sec)
    allowed = ({"all", effective} | ({"pwd"} if pwbd else set()) | ({"women"} if gender == "female" else set())
               | ({"transgender"} if gender == "transgender" else set()))  # ELIG-FIX-3
    for p in paths.values():
        if p["scope"] is not None and p["scope"] not in allowed:
            out.append(("I6", f"marks row scoped to one of {sorted(allowed)}",
                        f"{p['scope']} row ({p['required_pct']} %) for path {p['level']}"))
    twins: list[Who] = []
    if effective != "general":
        twins.append((effective, None, False, gender))
    if pwbd:
        twins.append(("general", None, True, gender))
    if effective != "general" or pwbd:
        twins.append(("general", None, False, gender))
    for twin in twins:
        for k, p in _paths(_sections(pack_id, key, twin)).items():
            mine = paths.get(k)
            if mine is None or _num(mine["required_pct"]) is None or _num(p["required_pct"]) is None:
                continue
            if _num(mine["required_pct"]) > _num(p["required_pct"]):
                label = f"{twin[0]}{'+PwBD' if twin[2] else ''}"
                out.append(("I6", f"<= {p['required_pct']} % (as {label}) for path {k[0]}",
                            f"{mine['required_pct']} % ({mine['scope']} row)"))

    ur = _sections(pack_id, key, ur_who)
    if creamy:
        # I1 — marks and attempts.
        for k, p in _paths(ur).items():
            mine = paths.get(k)
            if mine is not None and mine["required_pct"] != p["required_pct"]:
                out.append(("I1", f"UR marks {p['required_pct']} % for path {k[0]}",
                            f"{mine['required_pct']} % ({mine['scope']} row)"))
        if _attempts(ur) != _attempts(sec):
            out.append(("I1", f"UR attempts {_attempts(ur)}", f"attempts {_attempts(sec)}"))
    if pwbd:
        a_pw, a_plain = _attempts(sec), _attempts(_sections(pack_id, key, plain_who))
        if a_pw is not None and a_plain is not None and a_pw < a_plain:
            out.append(("I3", f"PwBD attempts >= {a_plain}", f"attempts {a_pw}"))

    # I7 — no qualification rule, never eligible.
    if not any(r.get("rule_type") in _QUALIFICATION_TYPES for r in legacy):
        dob = sec["age"]["born_on_or_before"] if sec["age"] else "1999-01-01"
        v = _verdict(pack_id, key, _dob(base, dob))
        if v["status"] == _PASS:
            out.append(("I7", "not eligible (no qualification rule)", "eligible"))
    return out


# ── findings on current packs (neither the pack nor the engine is changed) ──
#
# ``(pack, stream key or None, profile_id) → one-line reason``; each becomes a
# strict xfail. F1 (OBC creamy layer evaluated as OBC-NCL, 414 cases) was
# fixed in the engine by ELIG-TEST-1-F1 and is no longer listed.
_I6_EWS_THIRD_GENDER = ("I6 (out of scope for ELIG-FIX-3): an EWS third gender candidate gets the ews row "
                        "(55%), not the transgender row (50%): the category scope is picked before the gender "
                        "scope, and lowest-marks-wins is not in the engine yet.")
FINDINGS: dict[tuple[str, str | None, str], str] = {
    ("national-csir-ugc-net/2026", "jrf", "T-EWS-NOPWD"): _I6_EWS_THIRD_GENDER,
    ("national-csir-ugc-net/2026", "phd-admission", "T-EWS-NOPWD"): _I6_EWS_THIRD_GENDER,
    ("national-ugc-net/2026", "jrf", "T-EWS-NOPWD"): _I6_EWS_THIRD_GENDER,
    ("national-ugc-net/2026", "phd-only", "T-EWS-NOPWD"): _I6_EWS_THIRD_GENDER,
}
# The requirements page works out the age window from the central category and is
# not given the cycle's state category scheme (``schema2.with_scheme`` is applied
# by the verdict only), so an SEBC aspirant is shown the General window while the
# verdict gives the SEBC relaxation.
_I5_STATE_SCHEME = ("I5: the requirements page shows an SEBC aspirant the General age window; the verdict "
                    "applies the state category scheme (D20). Engine gap, not a pack error.")
_SEBC = tuple(f"{g}-OBCNCL-N-NOPWD" for g in "MFT")
_SEBC_NO_PWBD_ROW = _SEBC + tuple(f"{g}-OBCNCL-N-PWD" for g in "MFT")  # no PwBD relaxation to hide it
for _pack, _keys in {
    "gujarat-civil-judge/2025": ("civil-judge",),
    "gujarat-gpsc-class-1-2/2026": (
        "dysp", "govt-labour-officer", "asst-district-registrar", "superintendent-prohibition-excise",
        "social-welfare-officer", "asst-director-food-civil-supply", "asst-director-information",
        "chief-officer"),
    "gujarat-gpsc-dyso-deputy-mamlatdar/2025": ("dso-secretariat", "dso-vidhansabha", "dso-gpsc"),
}.items():
    for _key in _keys:
        for _profile in (_SEBC_NO_PWBD_ROW if _key == "dysp" else _SEBC):
            FINDINGS[(_pack, _key, _profile)] = _I5_STATE_SCHEME


def _finding(pack_id: str, key: str | None, profile_id: str) -> str | None:
    return FINDINGS.get((pack_id, key, profile_id))


# ── cases ───────────────────────────────────────────────────────────────────
#
# Each (pack, stream, profile) is one case. A case is skipped, a known finding
# (its own strict-xfail test, named pack|stream|profile), or run. Run cases are
# checked together, one test per (pack, stream): ~4 000 single tests would
# spend most of the time budget on per-test fixture overhead.

def _skip_reason(pack_id: str, key: str | None, row: dict[str, str]) -> str | None:
    flag = row["category_posts_reserved_in_stream"]
    if flag == "n/a":
        return None
    reserved = _reserved(pack_id, key)
    if reserved is None:
        return None if flag == "yes" else (
            "no reserved_posts in this stream: the posts flag is not an input; duplicate of the 'yes' twin")
    has = int(reserved.get(_RESERVED_KEY[_CATEGORY[row["category_claimed"]]]) or 0) > 0
    return None if has == (flag == "yes") else f"matrix flag posts_reserved={flag} disagrees with the pack"


def _streams() -> list[tuple[str, str | None]]:
    return [(pack_id, key) for pack_id in pack_ids() for key in _stream_keys(load_pack(pack_id))]


@functools.lru_cache(maxsize=None)
def matrix_cases() -> dict[str, list[tuple[str, str | None, str, str]]]:
    """``{run, skipped, xfail}`` → ``[(pack, stream, profile_id, reason)]``."""
    out: dict[str, list[tuple[str, str | None, str, str]]] = {"run": [], "skipped": [], "xfail": []}
    for pack_id, key in _streams():
        for row in MATRIX:
            pid = row["profile_id"]
            skip = _skip_reason(pack_id, key, row)
            finding = None if skip else _finding(pack_id, key, pid)
            kind = "skipped" if skip else "xfail" if finding else "run"
            out[kind].append((pack_id, key, pid, skip or finding or ""))
    return out


def test_matrix_fixture_is_the_definition():
    rows = read_csv()
    assert list(rows[0].keys()) == list(COLUMNS)
    assert rows == MATRIX
    assert len(rows) == 54 and len({r["profile_id"] for r in rows}) == 54


def test_every_case_is_run_skipped_or_a_finding():
    packs = pack_ids()
    assert packs, "no pack discovered under workbench/eligibility/packs"
    cases = matrix_cases()
    # Every discovered pack contributes cases (any new pack joins the matrix).
    assert {p for p, _ in _streams()} == set(packs)
    assert sum(len(v) for v in cases.values()) == len(_streams()) * len(MATRIX)
    assert cases["run"], "no case ran"


@pytest.mark.parametrize("pack_id,stream_key", _streams(),
                         ids=[f"{p}|{k or '-'}" for p, k in _streams()])
def test_profile_matrix(pack_id, stream_key):
    run = [pid for p, k, pid, _ in matrix_cases()["run"] if (p, k) == (pack_id, stream_key)]
    failures = [f"{pid} {i}: expected {e}; actual {a}"
                for pid in run for i, e, a in check(pack_id, stream_key, pid)]
    assert not failures, "\n".join(failures)


_XFAIL = matrix_cases()["xfail"]


@pytest.mark.parametrize("pack_id,stream_key,profile_id", [
    pytest.param(p, k, pid, id=f"{p}|{k or '-'}|{pid}", marks=pytest.mark.xfail(strict=True, reason=reason))
    for p, k, pid, reason in _XFAIL
])
def test_known_finding(pack_id, stream_key, profile_id):
    violations = check(pack_id, stream_key, profile_id)
    assert not violations, "\n".join(f"{i}: expected {e}; actual {a}" for i, e, a in violations)
