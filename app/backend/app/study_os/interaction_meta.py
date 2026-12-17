"""Item interaction metadata: ``metadata.interaction`` (IPL-4, decision IPL-d).

A question may carry a ``{"kind": <primitive>, ...}`` record that upgrades it
from a plain MCQ to a richer widget (error-spotting token selector, type-in,
reasoned elimination, evidence pin) or adds a reasoning board / tool beside it
(IPL-8: seating, grid, syllogism, inequality chain, family tree, direction
plot, code map; defined in :mod:`app.study_os.interaction_boards`). The record lives on
``mock_question_bank.metadata.interaction``; for a projected PYQ it may instead
come from ``pyq_questions.metadata.interaction``.

The contract mirrors :mod:`app.study_os.sequence_order`:

* :func:`validate` accepts only a complete, well-shaped record of a known kind
  that agrees with the question's own MCQ key. Anything else is invalid, and
  the item stays a plain MCQ. The answer key always wins.
* :func:`freeze` returns the private block frozen into ``question_snapshot``
  at attempt start, with option and stimulus references re-keyed to the frozen
  ids, or ``None``.
* :func:`public` is the pre-check view served by ``get_attempt``. It never
  carries a key: no ``error_index``, ``accept``, ``reasons`` or ``spans``.
* :func:`reveal` is the keyed view, served only by ``check_answer`` and
  ``get_review``.

Grading does not read this module. Items still grade on their MCQ key until a
primitive adds a grader branch (IPL-5).

References inside a record are resolved against the question:

* an option reference (``reasoned_elimination.reasons`` keys) is the bank
  option ``id``, its ``pyq_option_id`` lineage, or the 0-based ``option_index``
  written as a string (what an author sees at import time);
* a stimulus reference (``evidence_pin.stimulus_id``) is the stimulus ``id``,
  its ``pyq_stimulus_id`` lineage, or the 0-based position (as a string or int)
  in the question's stimuli in display order. A pin on an image, chart or
  diagram stimulus is refused (MEDIA-1): the item stays a plain MCQ.

Stdlib only.
"""
from __future__ import annotations

import re
from typing import Any, Callable

METADATA_KEY = "interaction"
STRETCH_KEY = "stretch"

# reasoned_elimination: why a wrong option is wrong. Fixed vocabulary; the
# learner picks one per eliminated option and the reveal shows the authored one.
REASON_CODES: tuple[str, ...] = (
    "contradicts_source",   # the passage / data says the opposite
    "not_supported",        # nothing in the source backs it
    "too_broad",            # claims more than the source allows
    "too_narrow",           # covers only part of what is asked
    "extreme_language",     # always / never / only where the source hedges
    "distorts_meaning",     # twists or reverses what the source says
    "out_of_scope",         # true, perhaps, but not what was asked
    "grammatically_wrong",  # breaks agreement, tense, article or idiom
    "wrong_word_sense",     # the word does not carry that meaning here
    "calculation_error",    # follows from an arithmetic slip
)

TOKEN_MIN, TOKEN_MAX = 2, 12
ACCEPT_MIN, ACCEPT_MAX = 1, 10
MAX_LEN_MIN, MAX_LEN_MAX = 1, 60
SPANS_MIN, SPANS_MAX = 1, 5

_WS = re.compile(r"\s+")


def _norm(text: Any) -> str:
    """Comparison form: case-folded, whitespace collapsed, edge punctuation off."""
    return _WS.sub(" ", str(text or "")).strip().strip(".,;:!?\"'()[]").strip().casefold()


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _nonempty_str(v: Any) -> bool:
    return isinstance(v, str) and bool(v.strip())


def utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


# --------------------------------------------------------------- question refs

def _options(question: dict | None) -> list[dict]:
    opts = (question or {}).get("options") or []
    return [o for o in opts if isinstance(o, dict)]


def _stimuli(question: dict | None) -> list[dict]:
    stims = [s for s in ((question or {}).get("stimuli") or []) if isinstance(s, dict)]
    return sorted(
        stims,
        key=lambda s: (s.get("display_order") is None, s.get("display_order") or 0),
    )


def _option_ref(question: dict, ref: Any) -> dict | None:
    """The option a record key names, or None. ``id`` and ``pyq_option_id``
    match first; a digit string falls back to ``option_index``."""
    ref = str(ref)
    for o in _options(question):
        if ref in {str(o.get("id")), str(o.get("pyq_option_id"))} - {"None", ""}:
            return o
    if ref.isdigit():
        for o in _options(question):
            if o.get("option_index") is not None and str(o.get("option_index")) == ref:
                return o
    return None


def _stimulus_ref(question: dict, ref: Any) -> dict | None:
    stims = _stimuli(question)
    if not _is_int(ref):
        ref_s = str(ref)
        for s in stims:
            if ref_s in {str(s.get("id")), str(s.get("pyq_stimulus_id"))} - {"None", ""}:
                return s
        if not ref_s.isdigit():
            return None
        ref = int(ref_s)
    return stims[ref] if 0 <= ref < len(stims) else None


def _correct_option(question: dict) -> dict | None:
    cid = (question or {}).get("correct_option_id")
    if cid is None:
        return None
    return next((o for o in _options(question) if str(o.get("id")) == str(cid)), None)


# ------------------------------------------------------------------- kinds

class _Kind:
    def __init__(
        self,
        *,
        keys: frozenset[str],
        shape: Callable[[dict], bool],
        cross: Callable[[dict, dict], bool],
        freeze: Callable[[dict, dict], dict | None],
        public: Callable[[dict], dict],
        reveal: Callable[[dict], dict],
    ) -> None:
        self.keys = keys
        self.shape = shape
        self.cross = cross
        self.freeze = freeze
        self.public = public
        self.reveal = reveal


# token_select (P5): pick the segment with the error, or "no error".

def _token_shape(r: dict) -> bool:
    tokens = r.get("tokens")
    if not isinstance(tokens, list) or not (TOKEN_MIN <= len(tokens) <= TOKEN_MAX):
        return False
    if not all(_nonempty_str(t) for t in tokens):
        return False
    if "error_index" not in r:
        return False
    idx = r["error_index"]
    return idx is None or (_is_int(idx) and 0 <= idx < len(tokens))


def _token_cross(r: dict, q: dict) -> bool:
    """When the options mirror the tokens, the record must name the keyed option.

    Options mirror the tokens by text when every token matches an option's text;
    otherwise, by position, when there is one option per token, optionally
    followed by one "no error" option. With neither, there is nothing to check
    against and the record stands on its own."""
    opts = _options(q)
    correct = _correct_option(q)
    tokens = [_norm(t) for t in r["tokens"]]
    idx = r["error_index"]
    texts = [_norm(o.get("option_text")) for o in opts]
    if correct is None:
        return False
    if all(t in texts for t in tokens):
        ctext = _norm(correct.get("option_text"))
        if idx is None:
            return ctext not in tokens
        return ctext == tokens[idx]
    if len(opts) in (len(tokens), len(tokens) + 1):
        pos = next(i for i, o in enumerate(opts) if o is correct)
        if idx is None:
            return len(opts) == len(tokens) + 1 and pos == len(tokens)
        return pos == idx
    return True


def _token_freeze(r: dict, q: dict) -> dict:
    return {"kind": "token_select", "tokens": list(r["tokens"]), "error_index": r["error_index"]}


# text_entry (P11): one word or a short fill-in, typed.

def _text_shape(r: dict) -> bool:
    max_len = r.get("max_len")
    if not _is_int(max_len) or not (MAX_LEN_MIN <= max_len <= MAX_LEN_MAX):
        return False
    accept = r.get("accept")
    if not isinstance(accept, list) or not (ACCEPT_MIN <= len(accept) <= ACCEPT_MAX):
        return False
    if not all(_nonempty_str(a) and len(a.strip()) <= max_len for a in accept):
        return False
    normed = [_norm(a) for a in accept]
    return all(normed) and len(set(normed)) == len(normed)


def _text_freeze(r: dict, q: dict) -> dict:
    return {"kind": "text_entry", "accept": [a.strip() for a in r["accept"]], "max_len": r["max_len"]}


# reasoned_elimination (P12): a reason for every wrong option.

def _reasons_shape(r: dict) -> bool:
    reasons = r.get("reasons")
    return (
        isinstance(reasons, dict)
        and bool(reasons)
        and all(isinstance(k, str) and k for k in reasons)
        and all(v in REASON_CODES for v in reasons.values())
    )


def _resolved_reasons(r: dict, q: dict) -> dict[str, str] | None:
    out: dict[str, str] = {}
    for ref, code in r["reasons"].items():
        opt = _option_ref(q, ref)
        if opt is None or str(opt["id"]) in out:
            return None
        out[str(opt["id"])] = code
    return out


def _reasons_cross(r: dict, q: dict) -> bool:
    correct = _correct_option(q)
    resolved = _resolved_reasons(r, q)
    if correct is None or resolved is None:
        return False
    wrong = {str(o["id"]) for o in _options(q)} - {str(correct["id"])}
    return set(resolved) == wrong


def _reasons_freeze(r: dict, q: dict) -> dict | None:
    resolved = _resolved_reasons(r, q)
    return {"kind": "reasoned_elimination", "reasons": resolved} if resolved is not None else None


# evidence_pin (P2): the span(s) of the passage that settle the answer.

def _pin_shape(r: dict) -> bool:
    sid = r.get("stimulus_id")
    if not (_nonempty_str(sid) or (_is_int(sid) and sid >= 0)):
        return False
    spans = r.get("spans")
    if not isinstance(spans, list) or not (SPANS_MIN <= len(spans) <= SPANS_MAX):
        return False
    prev_end = -1
    for s in spans:
        if not isinstance(s, dict) or set(s) != {"start", "end"}:
            return False
        start, end = s["start"], s["end"]
        if not (_is_int(start) and _is_int(end)) or not (0 <= start < end) or start < prev_end:
            return False
        prev_end = end
    return True


#: Stimulus types an evidence pin never targets (MEDIA-1). A pin highlights
#: spans of ``content_text``; on an image, chart or diagram that text is at most
#: a caption, and the practice panel would show it in place of the image. The
#: record is refused, so the item falls back to a plain MCQ and the media
#: renders normally. Same set as ``stimulus_media.MEDIA_STIMULUS_TYPES``.
PIN_REFUSED_STIMULUS_TYPES = frozenset({"image", "chart", "diagram"})


def _pin_cross(r: dict, q: dict) -> bool:
    stim = _stimulus_ref(q, r["stimulus_id"])
    if stim is None:
        return False
    if str(stim.get("stimulus_type") or "").strip().lower() in PIN_REFUSED_STIMULUS_TYPES:
        return False
    text = stim.get("content_text")
    if not _nonempty_str(text):
        return False
    return r["spans"][-1]["end"] <= utf16_len(text)


def _pin_freeze(r: dict, q: dict) -> dict | None:
    stim = _stimulus_ref(q, r["stimulus_id"])
    if stim is None or stim.get("id") is None:
        return None
    return {
        "kind": "evidence_pin",
        "stimulus_id": str(stim["id"]),
        "spans": [{"start": s["start"], "end": s["end"]} for s in r["spans"]],
    }


KINDS: dict[str, _Kind] = {
    "token_select": _Kind(
        keys=frozenset({"kind", "tokens", "error_index"}),
        shape=_token_shape,
        cross=_token_cross,
        freeze=_token_freeze,
        public=lambda f: {"kind": "token_select", "tokens": list(f["tokens"])},
        reveal=lambda f: {"kind": "token_select", "tokens": list(f["tokens"]), "error_index": f["error_index"]},
    ),
    "text_entry": _Kind(
        keys=frozenset({"kind", "accept", "max_len"}),
        shape=_text_shape,
        cross=lambda r, q: True,
        freeze=_text_freeze,
        public=lambda f: {"kind": "text_entry", "max_len": f["max_len"]},
        # Only the display answer: the other accepted spellings stay server-side.
        reveal=lambda f: {"kind": "text_entry", "max_len": f["max_len"], "answer": f["accept"][0]},
    ),
    "reasoned_elimination": _Kind(
        keys=frozenset({"kind", "reasons"}),
        shape=_reasons_shape,
        cross=_reasons_cross,
        freeze=_reasons_freeze,
        public=lambda f: {"kind": "reasoned_elimination", "vocabulary": list(REASON_CODES)},
        reveal=lambda f: {
            "kind": "reasoned_elimination",
            "vocabulary": list(REASON_CODES),
            "reasons": dict(f["reasons"]),
        },
    ),
    "evidence_pin": _Kind(
        keys=frozenset({"kind", "stimulus_id", "spans"}),
        shape=_pin_shape,
        cross=_pin_cross,
        freeze=_pin_freeze,
        public=lambda f: {"kind": "evidence_pin", "stimulus_id": f["stimulus_id"]},
        reveal=lambda f: {
            "kind": "evidence_pin",
            "stimulus_id": f["stimulus_id"],
            "spans": [dict(s) for s in f["spans"]],
        },
    ),
}


# IPL-8: reasoning boards and reasoning tools (study_os/interaction_boards.py).
from app.study_os import interaction_boards as _boards  # noqa: E402

for _name, _spec in _boards.kind_specs().items():
    KINDS[_name] = _Kind(**_spec)

BOARD_CHECK_KINDS = _boards.BOARD_CHECK_KINDS
SET_LEVEL_KINDS = _boards.SET_LEVEL_KINDS


# ------------------------------------------------------------------ public API

def shape_error(record: Any) -> str | None:
    """Why a record is malformed on its own (no question needed), or None."""
    if not isinstance(record, dict):
        return "interaction must be an object"
    kind = KINDS.get(record.get("kind")) if isinstance(record.get("kind"), str) else None
    if kind is None:
        return f"interaction.kind must be one of {'|'.join(KINDS)}; got {record.get('kind')!r}"
    extra = set(record) - kind.keys
    if extra:
        return f"interaction ({record['kind']}) has unknown keys: {', '.join(sorted(extra))}"
    if not kind.shape(record):
        return f"interaction ({record['kind']}) is malformed"
    return None


def validate(record: Any, question: dict | None = None) -> bool:
    """True only for a well-shaped record of a known kind that, when
    ``question`` is given, agrees with that question's MCQ key and stimuli."""
    if shape_error(record) is not None:
        return False
    if question is None:
        return True
    return bool(KINDS[record["kind"]].cross(record, question))


def cross_check_error(record: Any, question: dict) -> str | None:
    """Why a well-shaped record disagrees with ``question``, or None."""
    err = shape_error(record)
    if err:
        return err
    if not KINDS[record["kind"]].cross(record, question):
        return f"interaction ({record['kind']}) does not agree with the question's answer key or stimuli"
    return None


def freeze(record: Any, question: dict) -> dict | None:
    """Private block for ``question_snapshot.interaction``, or None (plain MCQ).

    ``question`` is the snapshot being frozen (its options and stimuli carry
    the ids the attempt will use)."""
    if not validate(record, question):
        return None
    return KINDS[record["kind"]].freeze(record, question)


def _frozen_kind(frozen: Any) -> _Kind | None:
    if not isinstance(frozen, dict):
        return None
    return KINDS.get(frozen.get("kind")) if isinstance(frozen.get("kind"), str) else None


def public(frozen: Any) -> dict | None:
    """Pre-check view. Never carries the key."""
    kind = _frozen_kind(frozen)
    try:
        return kind.public(frozen) if kind else None
    except (KeyError, TypeError, IndexError):
        return None


def reveal(frozen: Any) -> dict | None:
    """Keyed view, for ``check_answer`` and ``get_review`` only."""
    kind = _frozen_kind(frozen)
    try:
        return kind.reveal(frozen) if kind else None
    except (KeyError, TypeError, IndexError):
        return None


def board_check(frozen: Any, board: Any) -> bool | None:
    """IPL-8 "Check my board": whether the learner's board is complete and
    correct. None when ``frozen`` is not a server-checked board or ``board`` is
    malformed. Answers nothing else: never which cell, never a count."""
    if not isinstance(frozen, dict) or frozen.get("kind") not in BOARD_CHECK_KINDS:
        return None
    return _boards.board_matches(frozen, board)


# ---------------------------------------------------------- text_entry grading

TEXT_ANSWER_MAX = 200


def normalise_text_answer(text: Any) -> str:
    """The comparison form of a typed answer (IPL-5): case-folded, trimmed,
    inner whitespace collapsed, end punctuation stripped."""
    return _norm(text)


def text_entry_matches(frozen: Any, text: Any) -> bool | None:
    """Whether ``text`` is an accepted answer for a frozen ``text_entry`` block.

    None when the block is not a usable ``text_entry`` or ``text`` is empty
    after normalising, so the caller grades on the MCQ key instead."""
    if not isinstance(frozen, dict) or frozen.get("kind") != "text_entry":
        return None
    accept = frozen.get("accept")
    if not isinstance(accept, list) or not accept:
        return None
    typed = normalise_text_answer(text)
    if not typed:
        return None
    return typed in {normalise_text_answer(a) for a in accept}


def stretch_error(value: Any) -> str | None:
    """``metadata.stretch`` must be a strict boolean (IPL-e)."""
    return None if isinstance(value, bool) else f"stretch must be true or false; got {value!r}"
