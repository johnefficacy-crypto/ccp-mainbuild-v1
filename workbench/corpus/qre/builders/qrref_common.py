"""Shared helpers for the QRE-GIR-REF-<GROUP> builders (QR-REF-1, Reasoning).

Same contract as QA-REF-1 (``qaref_common``, imported, never edited):

* bands (QR-d): 1 = foundation L1–L2 · 2 = officer L2–L3 · 3 = officer L3–L4 + ``stretch``;
* quota (QRR-c): per microtopic 16 band-1 + 16 band-2 + 8 band-3 = 40; type-in only for
  numeric answers, at most 25 % of a microtopic; 4 options everywhere;
* puzzles / arrangements (QRR-d) are sets of 4–5 questions on one original stimulus,
  sharing a ``stimulus_group``; the set is one variant family;
* variant families (QRR-e): computed here, never hand-written. A standalone item's family is
  its microtopic + the rule type the builder records for it (generator + parameters, e.g.
  ``syl-two-32``; reasoning stems differ in names/letters, so the numeric template key of
  QA-REF would leave every item a singleton); no family exceeds ``FAMILY_CAP`` members (larger
  groups are split in build order);
* CNT-IPL-2: ``metadata.interaction`` board records (``Interactions``, ``validate_interactions``),
  gated after ``Batch.write()``: every record passes the real backend validator, seating / grid
  clue sets have exactly one solution, and every item is otherwise byte-identical to the
  committed ``out/`` JSON (else the old file is restored and the build fails);
* gates before ``Batch.write()``: quota/levels, length-cue 0, novelty (QR-f rules i–ii plus
  rule iii, option-set echo, i.e. ``novelty_check --options``) against the reasoning reference
  index (outside the repo); after it, key positions (no label above 30 %), family cap and
  set shape (contiguous, 4–5 items).

Reference books calibrate topic mix, pattern and difficulty only: no text, figures, option
sets or arrangements from them appear in any item.
"""
import os as _os
import re
from collections import Counter, OrderedDict

from qaref_common import (Batch, F, n, fr, length_cue, template_key, micro_short, BANDS, QUOTA,  # noqa: F401
                          TITA_CAP, NC, _REG)

REF_NOTE = ("QR-REF-1 authored item: topic mix, pattern and difficulty calibrated against reasoning reference books; "
            "original wording, entities and options — no text, arrangement or option set reproduced.")
DEFAULT_REF = _os.environ.get("QRE_REF_REASONING", r"D:\GovtExamAgent\qre-ref\reasoning")
FAMILY_CAP = 8
SET_SIZES = (4, 5)
SUBJECT = "general-intelligence-reasoning"
# stock question lines of the GIR-A engines, re-worded for this bank
STOCK_STEMS = {"Which of the following statements is true?": "Which one of these statements is correct?",
               "Which of the following statements is NOT true?": "Which one of these statements is incorrect?"}


def nth(k):
    """English ordinal: 1st, 2nd, 3rd, 4th, 11th, 21st, 23rd."""
    return f"{k}th" if 10 <= k % 100 <= 20 else f"{k}" + {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")


class EchoError(AssertionError):
    """mcq(clean=True) found no distractor set that clears the novelty gate: regenerate the item."""


class GirBatch:
    def __init__(self, group):
        self.group = group
        self.B = Batch(f"QRE-GIR-REF-{group}", SUBJECT, f"QRG{group}",
                       list_file=_os.path.join(_REG, "lists", f"GIR-REF-{group}.tsv"))
        self.rule = {}
        self.remap = None  # optional {old option text: new option text}, applied by shim()
        self.stem_remap = None  # optional {old stem substring: new substring}, applied by shim()
        self.text_remap = dict(STOCK_STEMS)  # stock engine stem lines re-worded (mcq() and shim())
        self._ref = None
        self.clean_default = False  # True: every mcq() picks a distractor set that clears rule (iii)
        self.ix = Interactions()  # CNT-IPL-2 board records

    # ---------- adding ----------
    def _tier(self, band, level, group):
        tier, levels = BANDS[band]
        assert level in levels, f"band {band} takes {levels}; got {level}"
        if level == "L4":
            assert group, "L4 is reserved for case sets (BRIEF_QRE)"
        return tier

    def _tag(self, qid, band, rule, group):
        q = self.B.Q[-1]
        assert q["id"] == qid
        q["metadata"] = {"band": band, **({"stretch": True} if band == 3 else {})}
        assert group or rule, f"{qid}: standalone items record a rule type (QRR-e)"
        self.rule[qid] = rule
        return qid

    def echo(self, micro, stem, options=(), ref_dir=DEFAULT_REF):
        """Novelty pre-check for a prospective item (rules i–iii): True if it would be rejected.
        Set builders call it to regenerate a set (fresh puzzle) instead of failing at finish()."""
        if self._ref is None:
            self._ref = NC._Ref(NC.load_index(ref_dir))
        q = {"id": "?", "microtopic_slug": micro, "stem": _remap_text(stem, self.text_remap),
             "_correct": options[0] if options else "", "_wrongs": [(o, "") for o in options[1:]]}
        return bool(NC.check([q], self._ref, options=len(options) == 4))

    def mcq(self, micro, band, level, stem, key, cands, steps, formula, trap, rule=None, fmt=None, unit="",
            kind="conceptual", group=None, clean=False):
        """cands = [(value, error)]; the first three distinct from the key and each other are used.
        clean=True (closed option vocabularies such as compass points): the first three-distractor
        combination, in candidate order, whose option set clears the novelty gate is used instead."""
        tier = self._tier(band, level, group)
        stem = _remap_text(stem, self.text_remap)
        fmt = fmt or n
        f = (lambda v: v if isinstance(v, str) else fmt(v) + unit)
        kt = f(key)
        seen, pool = {kt}, []
        for v, e in cands:
            t = f(v)
            if t in seen:
                continue
            seen.add(t)
            pool.append((t, e))
        wr = pool[:3]
        if clean or self.clean_default:
            from itertools import combinations
            wr = next((list(c) for c in combinations(pool, 3) if not self.echo(micro, stem, [kt] + [t for t, _ in c])), [])
            if not wr:
                raise EchoError(f"no distractor set clears the novelty gate: {stem[:90]!r}")
        assert len(wr) == 3, f"not enough distinct distractors: {stem[:90]!r} key={kt} got={wr}"
        qid = self.B.add(micro=micro, level=level, stem=stem, correct=kt, wrongs=wr, steps=steps,
                         formula=formula, trap=trap, kind="case" if group else kind, group=group, ref=REF_NOTE, tier=tier)
        return self._tag(qid, band, rule, group)

    def tita(self, micro, band, level, stem, value, steps, formula, trap, rule=None, group=None):
        tier = self._tier(band, level, group)
        assert float(value) == int(float(value)), f"type-in keys are integers; got {value!r}"
        qid = self.B.add_tita(micro=micro, level=level, stem=stem, value=int(float(value)), tolerance=0,
                              steps=steps, formula=formula, trap=trap, tier=tier, group=group)
        return self._tag(qid, band, rule, group)

    def shim(self, band, rule=None):
        """A reglib-``Batch``-shaped adapter for the seeded GIR-A engines (gira_logic / gira_arr /
        gira_misc): they call ``.add(...)``; the item is re-tiered from ``band``, gets the QR-REF note
        (plus the engine's own verification note) and is tagged with band/stretch and ``rule``."""
        X = self

        class _Shim:
            cat = X.B.cat
            Q = X.B.Q

            def add(self, micro, level, stem, correct, wrongs, steps, formula, trap, kind="conceptual", group=None,
                    verify_fact=False, ref=None, tier=None):
                t = X._tier(band, level, group)
                rm = X.remap or {}
                correct = rm.get(correct, correct)
                wrongs = [(rm.get(w, w), e) for w, e in wrongs]
                steps = [_remap_text(s, rm) for s in steps]
                stem = _remap_text(_remap_text(stem, X.stem_remap or {}), X.text_remap)
                note = REF_NOTE + ((" " + ref) if ref else "")
                qid = X.B.add(micro=micro, level=level, stem=stem, correct=correct, wrongs=wrongs, steps=steps,
                              formula=formula, trap=trap, kind=kind, group=group, ref=note, tier=t)
                return X._tag(qid, band, rule or f"engine:{kind}", group)

        return _Shim()

    # ---------- gates ----------
    def finish(self, ref_dir=DEFAULT_REF):
        Q = self.B.Q
        bad = []
        for slug in self.B.cat:
            mine = [q for q in Q if q["microtopic_slug"] == slug]
            bands = Counter(q["metadata"]["band"] for q in mine)
            tita = sum(1 for q in mine if q["question_kind"] == "tita")
            if any(bands[b] != QUOTA[b] for b in QUOTA) or tita > TITA_CAP:
                bad.append((slug, dict(bands), tita))
        for q in Q:
            b = q["metadata"]["band"]
            tier, levels = BANDS[b]
            assert q["exam_tier"] == tier and q["rubric_level"] in levels, q["id"]
            assert (q["metadata"].get("stretch") is True) == (b == 3), q["id"]
        if bad:
            for x in bad:
                print("QUOTA MISMATCH:", x)
            raise SystemExit(1)
        sets = check_sets(Q)
        cue = [q["id"] for q in Q if length_cue(q)]
        print(f"length-cue: {len(cue)}" + (f" {cue}" if cue else ""))
        if cue:
            raise SystemExit(1)
        assign_families(Q, self.group, self.rule)
        hits = NC.check(Q, self._ref or NC.load_index(ref_dir), options=True)
        for h in hits:
            print(f"NOVELTY {h['id']}\t{h['test']}\t{h['file']}\t{h['evidence']}")
        if hits:
            print(f"novelty: {len(hits)} hit(s) — rewrite the items; nothing written")
            raise SystemExit(1)
        print("novelty: 0 hits (rules i–iii)")
        out_path = _os.path.join(_REG, "out", f"{self.B.batch}.json")
        old = open(out_path, encoding="utf-8").read() if _os.path.isfile(out_path) else None
        self.B.write()
        self._write_interactions(out_path, old)
        kp = Counter(q["correct_label"] for q in Q if "correct_label" in q)
        mcq = sum(kp.values())
        assert max(kp.values()) <= 0.30 * mcq, f"key positions unbalanced: {dict(kp)}"
        lv = Counter((q["metadata"]["band"], q["rubric_level"]) for q in Q)
        fams = Counter(q["metadata"]["variant_family"] for q in Q)
        print(f"bands×levels {dict(sorted(lv.items()))} · MCQ {mcq} · TITA {len(Q) - mcq} · keys {dict(sorted(kp.items()))}")
        print(f"sets {sets} · variant families {len(fams)} · sizes {dict(sorted(Counter(fams.values()).items()))}")
        return Q


def _ix_write_interactions(self, out_path, old):
    """CNT-IPL-2 gates, in order: every record validates (CI2-c; a refused one is dropped and listed),
    then the items are byte-identical to the committed out/ JSON apart from metadata.interaction (CI2-b)."""
    Q = self.B.Q
    self.ix.resolve(Q)
    ok, bad = validate_interactions(Q, self.ix.records)
    self.ix.plain += bad
    for q in Q:
        if q["id"] in ok:
            q["metadata"][IX_KEY] = ok[q["id"]]
    if ok:
        lv = Counter(q["rubric_level"] for q in Q)
        _json.dump({"batch": self.B.batch, "subject": self.B.subject, "count": len(Q), "levels": lv, "questions": Q},
                   open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    if old is not None:
        was = strip_interaction(_json.loads(old)["questions"])
        now = strip_interaction(_json.loads(open(out_path, encoding="utf-8").read())["questions"])
        if was != now:
            open(out_path, "w", encoding="utf-8", newline="").write(old)
            diff = next(i for i, (a, b) in enumerate(zip(was + [None], now + [None])) if a != b)
            print(f"CI2-b: item {diff} differs from the committed out/ JSON beyond metadata.interaction — old file restored")
            raise SystemExit(1)
        print("CI2-b: items byte-identical to the committed out/ JSON apart from metadata.interaction")
    IM = load_interaction_meta()
    emitted = {q["id"]: q for q in _json.loads(open(out_path, encoding="utf-8").read())["questions"]
               if IX_KEY in q["metadata"]}
    assert all(IM.cross_check_error(q["metadata"][IX_KEY], bank_question(q)) is None for q in emitted.values())
    kinds = Counter(q["metadata"][IX_KEY]["kind"] for q in emitted.values())
    plain = Counter(k for _u, k, _r in self.ix.plain)
    print(f"interaction records: {len(emitted)} items {dict(kinds)} · units in scope {dict(self.ix.scope)} · "
          f"left plain {dict(plain)} · non-unique puzzles {len(self.ix.defects)}")
    for unit, kind, why in self.ix.plain:
        print(f"PLAIN\t{unit}\t{kind}\t{why}")
    return emitted


GirBatch._write_interactions = _ix_write_interactions


def _remap_text(s, rm):
    for a, b in rm.items():
        s = s.replace(a, b)
    return s


def check_sets(Q):
    """QRR-d: every stimulus group is contiguous, has 4–5 items and stays in one microtopic."""
    seen, order = OrderedDict(), []
    for i, q in enumerate(Q):
        g = q.get("stimulus_group")
        if g:
            seen.setdefault(g, []).append(i)
    for g, ix in seen.items():
        assert ix == list(range(ix[0], ix[0] + len(ix))), f"set {g} is not contiguous"
        assert len(ix) in SET_SIZES, f"set {g} has {len(ix)} items"
        assert len({Q[i]["microtopic_slug"] for i in ix}) == 1, f"set {g} spans microtopics"
    return len(seen)


def assign_families(Q, group, rules):
    """QRR-e. Set items -> their stimulus group id. Standalone items -> one family per
    (microtopic, rule type), split into chunks of at most FAMILY_CAP in build order."""
    keyed, count, per_slug = {}, Counter(), Counter()
    for q in Q:
        if q.get("stimulus_group"):
            q["metadata"]["variant_family"] = q["stimulus_group"]
            continue
        slug = q["microtopic_slug"]
        k = (slug, rules[q["id"]])
        if k not in keyed or count[keyed[k]] >= FAMILY_CAP:
            per_slug[slug] += 1
            keyed[k] = f"{group}-{micro_short(slug)}-{per_slug[slug]}"
        fam = keyed[k]
        count[fam] += 1
        q["metadata"]["variant_family"] = fam
    owner = {}
    for q in Q:
        f = q["metadata"]["variant_family"]
        assert owner.setdefault(f, q["microtopic_slug"]) == q["microtopic_slug"], f"family {f} spans two microtopics"
    sizes = Counter(q["metadata"]["variant_family"] for q in Q)
    assert max(sizes.values()) <= FAMILY_CAP, f"family above {FAMILY_CAP}: {sizes.most_common(1)}"
    return Q


def questions_clean(X, micro, geo, w, clues, rng, prefs, k):
    """``gira_arr.questions_for`` (unchanged engine) with a novelty filter: a question whose stem or
    option set would echo a reference question (rules i–iii) is dropped and the next preferred /
    fallback question type is tried. Weekday names, person letters and small counts are closed
    vocabularies, so a fresh puzzle alone does not clear rule (iii)."""
    from gira_arr import QFUN, FALLBACK
    from gira_engine import length_cue as _lc
    stim = geo.intro() + "\n\n" + "\n".join(f"- {c.text}" for c in clues)
    out, seen = [], set()
    for t in list(prefs) + FALLBACK:
        if len(out) >= k:
            break
        if t in seen and t not in ("odd_pairs", "rel"):
            continue
        for _ in range(12):
            q = QFUN[t](geo, w, rng, clues)
            if q is None:
                break
            texts = [q["correct"]] + [x[0] for x in q["wrongs"]]
            if len(q["wrongs"]) != 3 or len(set(texts)) != 4 or _lc(texts, q["correct"]):
                continue
            if any(q["q"] == o["q"] for o in out):
                continue
            if X.echo(micro, stim + "\n\n" + q["q"], texts):
                continue
            out.append(q)
            seen.add(t)
            break
    assert len(out) == k, f"only {len(out)} questions"
    return out


# ═══════════════════ CNT-IPL-2: reasoning-board records (metadata.interaction) ═══════════════════
# A builder hands each eligible item (or every item of a set) a record of one of the IPL-8 kinds;
# finish() keeps only records that pass the REAL validator (app/backend/app/study_os/interaction_meta.py,
# loaded by path) against the question as the converter will import it, and refuses to write if any
# item differs from the committed out/ JSON in anything but ``metadata.interaction`` (CI2-b / CI2-c).
# Seating and grid boards are kept only when the clue set has exactly one solution (CI2-d).
import importlib.util as _ilu  # noqa: E402
import json as _json  # noqa: E402
import types as _types  # noqa: E402

_REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))))
_STUDY_OS = _os.path.join(_REPO, "app", "backend", "app", "study_os")
IX_KEY = "interaction"


def load_interaction_meta():
    """``app.study_os.interaction_meta`` loaded by path (stdlib only). A process that already
    imported the backend package (the tests) gets the real module; a builder gets the same
    files under stub parent packages, so nothing else of the backend is imported."""
    import sys as _sys
    if "app.study_os.interaction_meta" in _sys.modules:
        return _sys.modules["app.study_os.interaction_meta"]
    for name, path in (("app", _os.path.join(_REPO, "app", "backend", "app")), ("app.study_os", _STUDY_OS)):
        if name not in _sys.modules:
            pkg = _types.ModuleType(name)
            pkg.__path__ = [path]
            _sys.modules[name] = pkg
    for mod in ("interaction_boards", "interaction_meta"):
        full = f"app.study_os.{mod}"
        if full not in _sys.modules:
            spec = _ilu.spec_from_file_location(full, _os.path.join(_STUDY_OS, f"{mod}.py"))
            m = _ilu.module_from_spec(spec)
            _sys.modules[full] = m
            spec.loader.exec_module(m)
            setattr(_sys.modules["app.study_os"], mod, m)
    return _sys.modules["app.study_os.interaction_meta"]


def bank_question(q):
    """The question as ``scripts/reg_corpus_to_import.py`` imports it and ``authored.check_interaction``
    cross-checks it: options in corpus order, ids ``option:<index>``, the keyed one as
    ``correct_option_id``."""
    opts = q.get("options") or []
    key = next((i for i, o in enumerate(opts) if o.get("is_correct")), None)
    return {"options": [{"id": f"option:{i}", "option_index": i, "option_text": o["text"]} for i, o in enumerate(opts)],
            "correct_option_id": f"option:{key}" if key is not None else None, "stimuli": []}


def strip_interaction(questions):
    """Questions with ``metadata.interaction`` removed (CI2-b comparison form)."""
    out = []
    for q in questions:
        q = dict(q)
        if IX_KEY in (q.get("metadata") or {}):
            q["metadata"] = {k: v for k, v in q["metadata"].items() if k != IX_KEY}
        out.append(q)
    return out


def validate_interactions(questions, records):
    """CI2-c gate. ``records``: {qid: record}. Returns ({qid: record} that pass the real validator
    and cross-check against the question, [(qid, kind, reason)] that do not)."""
    IM = load_interaction_meta()
    by_id = {q["id"]: q for q in questions}
    ok, bad = {}, []
    for qid, rec in records.items():
        bq = bank_question(by_id[qid])
        err = IM.cross_check_error(rec, bq)
        if err is None and IM.validate(rec, bq):
            ok[qid] = rec
        else:
            bad.append((qid, rec.get("kind"), f"validator refused: {err or 'invalid'}"))
    return ok, bad


class Interactions:
    """Per-batch record book: records, items left plain (with the reason), defects, scope counts."""

    def __init__(self):
        self.records = {}          # qid -> record, or a callable(final question) -> (record | None, reason)
        self.kinds = {}            # qid -> kind
        self.plain = []            # (unit, kind, reason)  unit = set id or item id
        self.defects = []          # (set id, solution count)
        self.scope = Counter()     # kind -> units considered
        self.hooks = []            # (kind, fn(final question) -> None if out of scope, else (record | None, reason))

    def per_question(self, kind, fn):
        """Build records from each written question (final option order)."""
        self.hooks.append((kind, fn))

    def add(self, qids, kind, record=None, reason=None, unit=None):
        unit = unit or (qids[0] if len(qids) == 1 else None)
        self.scope[kind] += 1
        if record is None:
            self.plain.append((unit, kind, reason))
            return False
        for qid in qids:
            self.records[qid] = record
            self.kinds[qid] = kind
        return True

    def resolve(self, questions):
        """Turn deferred records (built from the final option order) into records or plain entries."""
        by_id = {q["id"]: q for q in questions}
        for kind, fn in self.hooks:
            for q in questions:
                got = fn(q)
                if got is not None:
                    self.add([q["id"]], kind, got[0], got[1], q["id"])
        for qid, r in list(self.records.items()):
            if callable(r):
                rec, why = r(by_id[qid])
                if rec is None:
                    del self.records[qid]
                    self.plain.append((qid, self.kinds[qid], why))
                else:
                    self.records[qid] = rec

    def defect(self, qids, kind, unit, count):
        self.scope[kind] += 1
        self.defects.append((unit, count))
        self.plain.append((unit, kind, f"Defect: non-unique puzzle ({count} solutions)"))


# ---------- seating / grid boards from the GIR-A engines (geo, hidden world, clue list) ----------
ATTR_NAMES = {"dept": "Department", "boxcol": "Colour", "car": "Car", "city": "City", "fruit": "Fruit", "sport": "Sport",
              "subject": "Subject", "item": "Item"}
LINE_ATTR = {"box": "Box", "floor": "Floor", "time": "Time", "day": "Day", "month": "Date", "year": "Year"}


def solution_count(geo, clues, world, limit=20_000_000):
    """CI2-d: every world the clue set admits (exhaustive staged enumeration, gira_engine.solve).
    Returns the number of solutions, or None when the space is too large to enumerate."""
    from gira_engine import solve
    r = solve(geo.domains(), clues, limit)
    if r is None:
        return None
    return -1 if len(r) == 1 and r[0] != world else len(r)


def _clue_list(clues):
    return [{"text": c.text} for c in clues]


def seating_record(geo, w, clues):
    """board_seating for a Line(row) / RowMix / Circle world, or (None, reason)."""
    from gira_engine import P, F as FACING
    from gira_geo import Line, RowMix, Circle
    names = list(geo.names)
    seats = {names[e]: w[P][e] + 1 for e in range(geo.n)}
    facing = None
    if isinstance(geo, RowMix):
        layout, facing = "linear_one_side", {names[e]: ("north" if w[FACING][e] == 0 else "south") for e in range(geo.n)}
    elif isinstance(geo, Line):
        if geo.kind != "row":
            return None, f"a {geo.kind} order is a grid, not a seating board"
        layout = "linear_one_side"
    elif isinstance(geo, Circle):
        if geo.shape == "rect":
            return None, "rectangular table (two long sides, two ends): no board geometry"
        layout = "circle" if geo.shape == "circle" else "square"
        if geo.facing in ("mixed", "sq"):
            facing = {names[e]: ("in" if geo.fin(w, e) else "out") for e in range(geo.n)}
    else:
        return None, f"{type(geo).__name__} is not a seating geometry"
    if geo.n > 12:
        return None, f"{geo.n} seats (board limit 12)"
    if len(clues) > 20:
        return None, f"{len(clues)} clues (board limit 20)"
    rec = {"kind": "board_seating", "layout": layout, "seat_count": geo.n, "entities": names,
           "clues": _clue_list(clues), "facing": facing is not None,
           "solution": {"seats": seats, **({"facing": facing} if facing else {})}}
    return rec, None


def grid_record(geo, w, clues):
    """board_grid for a Line (floor / box / day / time / date / year), Match or floor×flat Grid world."""
    from gira_engine import P
    from gira_geo import Line, Grid, STG
    from gira_arr import Match
    names = list(geo.names)
    if geo.n > 6:
        return None, f"{geo.n} persons (grid limit 6 rows)"
    attrs, cells = [], {nm: {} for nm in names}
    if isinstance(geo, Line):
        if geo.kind not in LINE_ATTR:
            return None, f"a {geo.kind} order has no grid attribute"
        an = LINE_ATTR[geo.kind]
        attrs.append({"name": an, "values": [geo.label(i) for i in range(geo.n)], "one_to_one": True})
        for e in range(geo.n):
            cells[names[e]][an] = geo.label(w[P][e])
    elif isinstance(geo, Grid):
        floors = [f"Floor {f + 1}" for f in range(geo.nf)]
        attrs += [{"name": "Floor", "values": floors}, {"name": "Flat", "values": ["Flat A", "Flat B"]}]
        for e in range(geo.n):
            c = w[P][e]
            cells[names[e]]["Floor"] = floors[geo.fl(c)]
            cells[names[e]]["Flat"] = "Flat " + "AB"[geo.ft(c)]
    elif not isinstance(geo, Match):
        return None, f"{type(geo).__name__} is not a grid geometry"
    for i, at in enumerate(geo.attrs):
        an = ATTR_NAMES.get(at.key, at.key.title())
        attrs.append({"name": an, "values": list(at.vals), "one_to_one": True})
        for e in range(geo.n):
            cells[names[e]][an] = at.vals[w[STG[i]][e]]
    if not attrs or len(attrs) > 3:
        return None, f"{len(attrs)} attributes (grid takes 1–3)"
    if any(len(a["values"]) > 6 for a in attrs):
        return None, "an attribute has more than 6 values"
    if len(clues) > 20:
        return None, f"{len(clues)} clues (board limit 20)"
    return {"kind": "board_grid", "rows": names, "attributes": attrs, "clues": _clue_list(clues), "solution": cells}, None


def board_for_set(X, qids, unit, kind, geo, w, clues):
    """Build, uniqueness-check (CI2-d) and book a set's board. ``kind``: board_seating | board_grid."""
    rec, why = (seating_record if kind == "board_seating" else grid_record)(geo, w, clues)
    if rec is None:
        return X.ix.add(qids, kind, None, why, unit)
    n = solution_count(geo, clues, w)
    if n is None:
        return X.ix.add(qids, kind, None, "clue space too large to prove a unique solution", unit)
    if n == -1:
        return X.ix.add(qids, kind, None, "the unique solution differs from the builder's world", unit)
    if n != 1:
        X.ix.defect(qids, kind, unit, n)
        return False
    return X.ix.add(qids, kind, rec, None, unit)


# ---------- statement/conclusion keys (SYL, INQ) ----------
_ROMAN = ("I", "II", "III", "IV")


def definite_set(key_text):
    """The conclusions an option of the ``Just I holds`` family claims must hold (either-or partners
    excluded: neither of them holds on its own). None for an option outside that family."""
    t = key_text.strip().rstrip(".")
    low = t.lower()
    if low.startswith(("neither", "none")):
        return set()
    if low.startswith("both"):
        return {"I", "II"}
    if low.startswith("all of"):
        return {"I", "II", "III"}
    if low.startswith("either"):
        return set()
    if low.startswith("just "):
        body = t[5:].rsplit(" hold", 1)[0]
        body = body.split(" and either ")[0]
        return {x.strip() for x in body.replace(" and ", ",").split(",") if x.strip() in _ROMAN}
    return None


def stem_block(stem, head):
    """Lines of the block that follows ``head`` in a stem (up to the next blank line)."""
    if head not in stem:
        return None
    out = []
    for line in stem.split(head, 1)[1].lstrip("\n").split("\n"):
        if not line.strip():
            break
        out.append(line.strip())
    return out


def numbered(lines):
    """``I. text`` lines → [text, …] in order, or None."""
    out = []
    for i, line in enumerate(lines or []):
        pre = f"{_ROMAN[i]}. " if i < len(_ROMAN) else None
        if not pre or not line.startswith(pre):
            return None
        out.append(line[len(pre):])
    return out or None


# ---------- syllogism records from the GIR-L sentence forms ----------
_SYL_POSS = re.compile(r"^(All|Some) (\w+) (not )?being (\w+) is a possibility$")
_SYL_POSS_NO = re.compile(r"^No (\w+) being an? (\w+) is a possibility$")
_SYL_FORMS = [(re.compile(r"^All (\w+) are (\w+)$"), "all"), (re.compile(r"^Some (\w+) are not (\w+)$"), "some_not"),
              (re.compile(r"^Some (\w+) are (\w+)$"), "some"), (re.compile(r"^No (\w+) is an? (\w+)$"), "no")]


def _plural():
    from gira_logic import NOUNS
    m = {sg: pl for pl, sg in NOUNS}
    m.update({pl: pl for pl, _ in NOUNS})
    return m


def syl_prop(sentence):
    """One engine sentence → ({q, a, b}, is_possibility) or (None, reason)."""
    t = sentence.strip().rstrip(".")
    pl = _plural()
    if t.startswith("Only a few "):
        return None, "an 'only a few' statement has no single quantifier in the board's normal form"
    if t.startswith("Only "):
        return None, "an 'only' statement has no single quantifier in the board's normal form"
    m = _SYL_POSS_NO.match(t)
    if m:
        a, b, q, poss = m.group(1), m.group(2), "no", True
    elif _SYL_POSS.match(t):
        m = _SYL_POSS.match(t)
        q = {"All": "all", "Some": "some_not" if m.group(3) else "some"}[m.group(1)]
        a, b, poss = m.group(2), m.group(4), True
    else:
        for rx, q in _SYL_FORMS:
            m = rx.match(t)
            if m:
                a, b, poss = m.group(1), m.group(2), False
                break
        else:
            return None, f"sentence outside the board's normal form: {t!r}"
    if a not in pl or b not in pl:
        return None, f"unknown term in {t!r}"
    return {"q": q, "a": pl[a], "b": pl[b]}, poss


def syllogism_record(q):
    """(record, None) for a statements-and-conclusions item whose sentences fit the normal form and whose
    key agrees with the recomputed verdicts; (None, reason) otherwise."""
    stem = q["stem"]
    if "Statements:" not in stem:
        if "Statement I:" in stem:
            return None, "missing-premise item: the options are candidate statements, so a board would show the key"
        return None, "Venn / set-count item: no statements and conclusions"
    st_lines = stem_block(stem, "Statements:")
    which = "Conclusions:" not in stem
    co_lines = [o["text"] for o in q["options"]] if which \
        else numbered(stem_block(stem, "Conclusions:"))
    if not st_lines or not co_lines:
        return None, "could not read the statements and conclusions"
    st, co, poss = [], [], []
    for line in st_lines:
        p, why = syl_prop(line)
        if p is None:
            return None, why
        if why:
            return None, "possibility wording in a statement"
        st.append(p)
    for line in co_lines:
        p, why = syl_prop(line)
        if p is None:
            return None, why
        co.append(p)
        poss.append(why)
    if len(st) > 4 or len(co) > 4:
        return None, "more than 4 statements or conclusions"
    terms = {t for p in st for t in (p["a"], p["b"])}
    if len(terms) > 4:
        return None, f"{len(terms)} terms (board limit 4)"
    if any(t not in terms for p in co for t in (p["a"], p["b"])):
        return None, "a conclusion uses a term outside the statements"
    load_interaction_meta()
    boards = __import__("sys").modules["app.study_os.interaction_boards"]
    rec = {"kind": "syllogism", "statements": st, "conclusions": co}
    verdicts = boards._syllogism_verdicts(boards._syllogism_key(rec))
    if verdicts is None:
        return None, "statements are inconsistent under the board's non-empty-term rule"
    rec["verdicts"] = list(verdicts)
    # the item's own reading of each conclusion: a definite one holds iff it follows; a possibility one
    # holds iff it is possible (the engine never asks a possibility that is already definite)
    holds = {_ROMAN[i] for i, v in enumerate(verdicts) if (v == "possible" if poss[i] else v == "follows")}
    if any(p and v == "follows" for p, v in zip(poss, verdicts)):
        return None, "a possibility conclusion that is already definite has no board verdict"
    key = next(o for o in q["options"] if o["is_correct"])
    if which:
        want = {_ROMAN[q["options"].index(key)]}  # options in corpus order, as bank_question imports them
    else:
        want = definite_set(key["text"])
    if want is None or holds != want:
        return None, f"recomputed verdicts {list(verdicts)} do not match the key {key['text']!r}"
    return rec, None


# ---------- inequality_chain records from the GIR-L chain forms ----------
_INEQ_OP = {">": ">", "<": "<", "=": "=", "≥": ">=", "≤": "<="}
_INEQ_TOKEN = re.compile(r"\s*([A-Z])\s*")


def _ineq_links(chain, ops):
    """'D = A > B = C' (symbols in ``ops``) → [{a, op, b}, …] adjacent links, or None."""
    parts = chain.strip().split(" ")
    if len(parts) < 3 or len(parts) % 2 == 0:
        return None
    terms, syms = parts[0::2], parts[1::2]
    if not all(re.fullmatch(r"[A-Z]", t) for t in terms) or not all(s in ops for s in syms):
        return None
    return [{"a": terms[i], "op": ops[syms[i]], "b": terms[i + 1]} for i in range(len(syms))]


def _ineq_legend(stem):
    """Coded items: {symbol: op} from the "'P @ Q' means 'P is … Q'." lines."""
    from gira_logic import MEAN, MEAN2
    by_meaning = {}
    for table in (MEAN, MEAN2):
        for op, words in table.items():
            by_meaning[words] = _INEQ_OP[op]
    out = {}
    for sym, words in re.findall(r"'P (\S+) Q' means 'P is ([^']+) Q'", stem):
        if words not in by_meaning:
            return None
        out[sym] = by_meaning[words]
    return out


def inequality_record(q):
    stem = q["stem"]
    if "Statements:" not in stem or "Conclusions:" not in stem:
        return None, "expression / symbol-fill item: no statements-and-conclusions to judge"
    ops = _INEQ_OP
    if "' means '" in stem:
        ops = _ineq_legend(stem)
        if not ops:
            return None, "could not decode the symbol legend"
    st_line = stem_block(stem, "Statements:") or [stem.split("Statements:", 1)[1].split("\n", 1)[0]]
    st_text = " ".join(st_line).strip()
    st = []
    for chain in st_text.split(";"):
        links = _ineq_links(chain, ops)
        if links is None:
            return None, f"statement outside the chain form: {chain.strip()!r}"
        st += links
    co = []
    for line in numbered(stem_block(stem, "Conclusions:")) or []:
        links = _ineq_links(line, ops)
        if links is None or len(links) != 1:
            return None, f"conclusion outside the single-relation form: {line!r}"
        co += links
    if not co:
        return None, "could not read the conclusions"
    terms = {t for p in st for t in (p["a"], p["b"])}
    if len(st) > 6:
        return None, f"{len(st)} statement links (board limit 6)"
    if len(terms) > 8:
        return None, f"{len(terms)} terms (board limit 8)"
    load_interaction_meta()
    boards = __import__("sys").modules["app.study_os.interaction_boards"]
    closure = boards._ineq_closure(st)
    if closure is None:
        return None, "statements contradict"
    verdicts = ["follows" if boards._ineq_follows(closure, p) else "does_not_follow" for p in co]
    key = next(o for o in q["options"] if o["is_correct"])
    want = definite_set(key["text"])
    if want is None or {_ROMAN[i] for i, v in enumerate(verdicts) if v == "follows"} != want:
        return None, f"recomputed verdicts {verdicts} do not match the key {key['text']!r}"
    return {"kind": "inequality_chain", "statements": st, "conclusions": co, "verdicts": verdicts}, None


# ---------- family_tree records from the GIR-B kinship model ----------
FAMILY_WORDS = {"husband", "wife", "father", "mother", "son", "daughter", "brother", "sister", "grandfather", "grandmother",
                "grandson", "granddaughter", "uncle", "aunt", "nephew", "niece", "cousin", "father-in-law", "mother-in-law",
                "son-in-law", "daughter-in-law", "brother-in-law", "sister-in-law"}


def family_record(kin, names, statements, x, y, world=None):
    """Deferred family_tree record: ``names`` maps each shown name to its slot in ``kin``; ``world`` is the
    slot → gender map for a fully fixed family (tree puzzles), else the genders the statements fix.
    The tree holds named people only; the gate requires the board's relation for every pair of names to
    agree with the kinship engine wherever either gives a relation the board can name, and the asked
    relation to equal the key."""
    def build(q):
        slot = dict(names)
        name_of = {s: nm for nm, s in slot.items()}
        if world is not None:
            G = world
        else:  # a gender the statements fix, directly or through a couple (same in every consistent world)
            ws = kin.worlds()
            G = {p: (ws[0][p] if ws and all(w[p] == ws[0][p] for w in ws) else None) for p in kin.g}
        parents, spouses, seen = [], [], set()
        for nm, s in slot.items():
            if s in kin.pc:
                for p in sorted(kin.cp[kin.pc[s]]):
                    if p in name_of:
                        parents.append({"parent": name_of[p], "child": nm})
            sp = kin.spouse_of(s)
            if sp in name_of and frozenset((nm, name_of[sp])) not in seen:
                seen.add(frozenset((nm, name_of[sp])))
                spouses.append([nm, name_of[sp]])
        genders = {nm: G[s].upper() for nm, s in slot.items() if G.get(s)}
        rec = {"kind": "family_tree", "persons": list(slot), "statements": list(statements),
               "tree": {"parents": parents, "spouses": spouses, "genders": genders}, "asks": {"a": x, "b": y}}
        if len(slot) > 12:
            return None, f"{len(slot)} people (board limit 12)"
        if not parents and not spouses:
            return None, "no parent or spouse link among the named people"
        load_interaction_meta()
        boards = __import__("sys").modules["app.study_os.interaction_boards"]
        fam = boards._Family(rec["tree"], rec["persons"])
        if not fam.valid():
            return None, "the named people do not form a valid board tree"

        def engine(a, b):
            if world is not None:
                return kin.rel(slot[a], slot[b], world, False)
            s = kin.rel_set(slot[a], slot[b], False)
            return next(iter(s)) if len(s) == 1 else None

        pairs = [(a, b) for a in slot for b in slot if a != b]
        if any(kin.pc.get(slot[a]) is not None and kin.pc.get(slot[a]) == kin.pc.get(slot[b])
               and b not in fam.siblings(a) for a, b in pairs):
            return None, "a sibling link with no named parent: the board draws named people only"
        for a, b in pairs:
            want, got = engine(a, b), fam.relation(a, b)
            if (want in FAMILY_WORDS or got is not None) and want != got:
                return None, f"board reads {a}→{b} as {got!r}, the statements give {want!r}"
        key = next(o for o in q["options"] if o["is_correct"])["text"].strip().lower().replace(" ", "-")
        if fam.relation(x, y) != key:
            return None, f"key {key!r} is outside the board's relation vocabulary (side or generation qualifier)"
        return rec, None
    return build


# ---------- direction_plot records from the GIR-D stem forms ----------
_COMPASS = {"north": "N", "east": "E", "south": "S", "west": "W", "north-east": "NE", "north-west": "NW",
            "south-east": "SE", "south-west": "SW"}
_OPP = {"N": "S", "S": "N", "E": "W", "W": "E", "NE": "SW", "SW": "NE", "NW": "SE", "SE": "NW"}
_WALK = re.compile(r"^([A-Z][a-z]+) starts from a point facing ([a-z-]+) and walks (\d+) m((?:,(?: then)? turns (?:right|left) and walks \d+ m)*)\. ")
_LEG = re.compile(r"turns (right|left) and walks (\d+) m")
_LEGS2 = re.compile(r"^([A-Z][a-z]+) walks (\d+) m towards the ([a-z]+) and then (\d+) m towards the ([a-z]+)\. ")
_REL = re.compile(r"([A-Z]) is (\d+) m ([a-z]+) of ([A-Z])\.")
_CODED = re.compile(r"'P (\S+) Q' means P is to the ([a-z]+) of Q")


def _dir_tail(text):
    m = re.search(r"\b(north-east|north-west|south-east|south-west|north|south|east|west)\b", text.lower())
    return _COMPASS[m.group(1)] if m else None


def _first_int(text):
    m = re.search(r"\d+(?:\.\d+)?", text)
    return float(m.group(0)) if m else None


def direction_record(q):
    stem = q["stem"]
    opts = q.get("options") or []
    key = next((o["text"] for o in opts if o["is_correct"]), None)
    if " start from the same point." in stem or "'s starting point." in stem:
        return None, "two walkers: the board plots one path"
    if "walks some distance" in stem:
        return None, "a leg of unknown length is the question: the board needs every distance"
    if "shadow" in stem:
        return None, "shadow item: no walk to plot"
    if "renamed" in stem:
        return None, "answer is given in renamed directions, not on the board's compass"
    moves, start, question = None, None, None
    m = _WALK.match(stem)
    if m:
        start = _COMPASS.get(m.group(2))
        moves = [{"dir": start, "distance": int(m.group(3))}] + \
            [{"turn": t, "distance": int(d)} for t, d in _LEG.findall(m.group(4))]
        question = stem[m.end():]
    m2 = _LEGS2.match(stem)
    if m2:
        moves = [{"dir": _COMPASS[m2.group(3)], "distance": int(m2.group(2))},
                 {"dir": _COMPASS[m2.group(5)], "distance": int(m2.group(4))}]
        question = stem[m2.end():]
    if moves is None:
        rels = _REL.findall(stem)
        coded = dict(_CODED.findall(stem))
        if coded:
            rels = [(a, d, coded[s], b) for a, s, b, d in re.findall(r"([A-Z]) (\S+) ([A-Z]) \((\d+) m\)", stem)
                    if s in coded]
        tm = re.search(r"(?:direction is|direction is) ([A-Z]) (?:with respect to|from) ([A-Z])\?", stem)
        if not rels or not tm:
            return None, "turns without walking: nothing to plot" if " turns " in stem else "could not read a walk"
        target, ref = tm.group(1), tm.group(2)
        edges = {}
        for a, d, w, b in rels:
            if w not in _COMPASS:
                return None, f"direction word {w!r}"
            edges.setdefault(b, []).append((a, _COMPASS[w], int(d)))
            edges.setdefault(a, []).append((b, _OPP[_COMPASS[w]], int(d)))
        path, seen, todo = {ref: []}, {ref}, [ref]
        while todo:
            cur = todo.pop(0)
            for nxt, w, d in edges.get(cur, []):
                if nxt not in seen:
                    seen.add(nxt)
                    path[nxt] = path[cur] + [{"dir": w, "distance": d, "text": f"{cur} → {nxt}"}]
                    todo.append(nxt)
        if target not in path:
            return None, "the two points are not linked by the statements"
        moves, question = path[target], stem[tm.start():]
    if len(moves) > 10:
        return None, f"{len(moves)} legs (board limit 10)"
    load_interaction_meta()
    boards = __import__("sys").modules["app.study_os.interaction_boards"]
    x, y = boards.plot(start, moves)
    d = round((x * x + y * y) ** 0.5, 6)
    bearing = boards.bearing(x, y)
    rec = {"kind": "direction_plot", "start_facing": start, "moves": moves,
           "answer": {"x": x, "y": y, "distance": d, "direction": bearing}}
    if key is None:  # TITA: the plot only
        return rec, None
    ql = question.lower()
    heading = None
    if start:
        h = boards.DIRS.index(start)
        for mv in moves[1:]:
            h = (h + boards.TURNS[mv["turn"]]) % 8
        heading = boards.DIRS[h]
    if "facing now" in ql:
        if _dir_tail(key) != heading:
            return None, "final heading does not match the key"
        return rec, None
    num, word = _first_int(key), _dir_tail(key)
    if "reach the starting point" in ql:
        ok = num is not None and abs(num - d) <= 0.01 and word == _OPP.get(bearing)
        rec["asks"] = "distance"
    elif num is not None:
        ok = abs(num - d) <= 0.01 and (word is None or word == bearing)
        rec["asks"] = "distance"
    else:
        ok = word == bearing
        rec["asks"] = "direction"
    if not ok:
        return None, f"plot ({x}, {y}) does not match the key {key!r}"
    return rec, None


# ---------- code_map records (letter shift, letter→symbol, word message) ----------
COD_SCOPE = ("reas-letter-shifting-and-alphabet-position", "reas-letter-to-symbol-coding", "reas-word-substitution-message-coding")
_SHF = re.compile(r"^A code turns ([A-Z]+) into ([A-Z]+)\. Under the same rule, (?:what does ([A-Z]+) turn into|which word has been coded as ([A-Z]+))\?$")
_SYM = re.compile(r"^In a code language, (.+?)\. (?:How is ([A-Z]+) written in that language|Which word is written as (\S+))\?$")
_SYM_PAIR = re.compile(r"([A-Z]+) is written as (\S+)")
_MSG_PAIR = re.compile(r"^- '([a-z ]+)' is written as '([a-z ]+)'$", re.M)


def _letter_map(pairs):
    m = {}
    for plain, code in pairs:
        if len(plain) != len(code):
            return None
        for a, b in zip(plain, code):
            if m.setdefault(a, b) != b:
                return None
    return m


def _msg_map(pairs):
    """Word → code fixed by the sentences (a word's code is in every sentence that has the word and in no
    other), with elimination; None unless every word is fixed."""
    sents = [(set(p.split()), set(c.split())) for p, c in pairs]
    words = set().union(*(w for w, _ in sents))
    codes = set().union(*(c for _, c in sents))
    cand = {}
    for w in words:
        s = set(codes)
        for ws, cs in sents:
            s &= cs if w in ws else (codes - cs)
        cand[w] = s
    fixed, changed = {}, True
    while changed:
        changed = False
        for w, s in cand.items():
            s -= {c for x, c in fixed.items() if x != w}
            if len(s) == 1 and w not in fixed:
                fixed[w] = next(iter(s))
                changed = True
    if len(fixed) != len(words):
        return None
    order = list(dict.fromkeys(w for p, _ in pairs for w in p.split()))  # first appearance: stable across runs
    return {w: fixed[w] for w in order}


def code_record(q):
    slug = q["microtopic_slug"]
    if not slug.startswith(COD_SCOPE):
        return None  # number / conditional / word-formation coding: out of scope (CI2-a)
    stem, opts = q["stem"].strip(), q.get("options") or []
    key = next((o["text"] for o in opts if o["is_correct"]), None)
    m = _SHF.match(stem)
    if m:
        plain, code, ask, dec = m.groups()
        shifts = {(ord(b) - ord(a)) % 26 for a, b in zip(plain, code)}
        atbash = all(ord(a) + ord(b) == 155 for a, b in zip(plain, code))  # reverse alphabet: A↔Z, B↔Y, …
        if len(plain) != len(code) or (len(shifts) != 1 and not atbash):
            return None, "rule depends on the letter's place: not a fixed letter-for-letter code"
        word = ask or key
        letters = sorted(set(plain) | set(word))
        if len(shifts) == 1:
            d = shifts.pop()
            cmap = {a: chr((ord(a) - 65 + d) % 26 + 65) for a in letters}
        else:
            cmap = {a: chr(155 - ord(a)) for a in letters}
        rec = {"kind": "code_map", "unit": "letter", "pairs": [{"plain": plain, "code": code}], "map": cmap}
        enc = "".join(cmap[a] for a in word)
        if ask:
            rec["asks"] = {"plain": ask}
            ok = enc == key
        else:
            ok = enc == dec
        return (rec, None) if ok else (None, f"the shift rule does not give the key {key!r}")
    m = _SYM.match(stem)
    if m:
        pairs = _SYM_PAIR.findall(m.group(1))
        cmap = _letter_map(pairs)
        if not pairs or cmap is None:
            return None, "codes are not written letter for letter in place (e.g. reversed)"
        ask, dec = m.group(2), m.group(3)
        rec = {"kind": "code_map", "unit": "letter", "pairs": [{"plain": p, "code": c} for p, c in pairs], "map": cmap}
        word = ask or key
        if any(a not in cmap for a in word):
            return None, "the asked word uses a letter no pair codes"
        enc = "".join(cmap[a] for a in word)
        if ask:
            rec["asks"] = {"plain": ask}
            ok = enc == key
        else:
            ok = enc == dec
        if len(cmap) > 40:
            return None, "more than 40 coded letters"
        return (rec, None) if ok else (None, f"the pairs' letter map does not give the key {key!r}")
    pairs = _MSG_PAIR.findall(stem)
    if pairs:
        cmap = _msg_map(pairs)
        if cmap is None:
            return None, "the sentences leave some word's code open, and the board needs every word coded"
        rec = {"kind": "code_map", "unit": "word", "pairs": [{"plain": p, "code": c} for p, c in pairs], "map": cmap}
        am = re.search(r"What is the code for '([a-z]+)'\?$", stem)
        if am:
            rec["asks"] = {"plain": am.group(1)}
            if cmap.get(am.group(1)) != key:
                return None, f"the word map does not give the key {key!r}"
        return rec, None
    if "jumbled order" in stem:
        return None, "symbols are jumbled within each word: no positional letter map"
    return None, "alphabet-position item: no code pairs"
