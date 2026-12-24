"""NOTES-HOLD-1 — scripts/topic_note_holds.py: held notes are never called free,
and any doubt about the lists stops the run instead of freeing a note."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[4]
_SPEC = importlib.util.spec_from_file_location("topic_note_holds", _ROOT / "scripts" / "topic_note_holds.py")
tnh = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("topic_note_holds", tnh)
_SPEC.loader.exec_module(tnh)


def make(root: Path, name: str = "f1", codes=("a", "b", "c", "d"), hold="b\n", visuals="b\nc\n") -> Path:
    folder = root / name
    (folder / "notes").mkdir(parents=True)
    for c in codes:
        (folder / "notes" / f"{c}.json").write_text(json.dumps({"card_code": c}), encoding="utf-8")
    for fname, text in (("hold.txt", hold), ("hold-visuals.txt", visuals)):
        if text is not None:
            (folder / fname).write_text(text, encoding="utf-8")
    return folder


def test_codes_prints_only_notes_on_neither_list(tmp_path, capsys):
    assert tnh.main([str(make(tmp_path)), "--codes"]) == 0
    out = capsys.readouterr()
    assert out.out.split() == ["a", "d"]
    assert "4 notes, 2 held, 2 free" in out.err


def test_default_report_names_every_reason(tmp_path, capsys):
    assert tnh.main([str(make(tmp_path))]) == 0
    out = capsys.readouterr().out
    assert "held  b: fact check, photo or map" in out
    assert "held  c: photo or map" in out


def test_check_refuses_held_and_unknown_codes(tmp_path, capsys):
    folder = str(make(tmp_path))
    assert tnh.main([folder, "--check", "a", "d"]) == 0
    capsys.readouterr()
    assert tnh.main([folder, "--check", "a", "b", "zz"]) == 1
    out = capsys.readouterr().out
    assert "REFUSED  b: held for fact check, photo or map" in out
    assert "REFUSED  zz: not a note" in out
    assert "free     a" in out


def test_comments_blank_lines_windows_line_ends_and_bom(tmp_path, capsys):
    folder = make(tmp_path, hold="", visuals="")
    (folder / "hold.txt").write_bytes(b"\xef\xbb\xbfa\r\n\r\n# note\r\n  b  \r\n")
    assert tnh.main([str(folder), "--codes"]) == 0
    assert capsys.readouterr().out.split() == ["c", "d"]


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"hold": None}, "hold.txt: missing"),
        ({"visuals": None}, "hold-visuals.txt: missing"),
        ({"hold": "typo\n"}, "'typo' matches no note"),
        ({"codes": ()}, "no notes/*.json"),
    ],
)
@pytest.mark.parametrize("mode", [["--codes"], ["--check", "a"], []])
def test_doubtful_input_stops_and_frees_nothing(tmp_path, capsys, kwargs, message, mode):
    assert tnh.main([str(make(tmp_path, **kwargs)), *mode]) == 2
    out = capsys.readouterr()
    assert out.out == ""
    assert message in out.err


@pytest.mark.parametrize("text", ["{", "[]", '{"card_code": ""}'])
def test_unreadable_note_stops(tmp_path, capsys, text):
    folder = make(tmp_path)
    (folder / "notes" / "bad.json").write_text(text, encoding="utf-8")
    assert tnh.main([str(folder), "--codes"]) == 2
    assert capsys.readouterr().out == ""


def test_same_code_in_two_folders_stops(tmp_path, capsys):
    one, two = make(tmp_path, "f1"), make(tmp_path, "f2", hold="", visuals="")
    assert tnh.main([str(one), str(two), "--codes"]) == 2
    out = capsys.readouterr()
    assert out.out == "" and "appears twice" in out.err


def test_wildcard_is_expanded_by_the_script(tmp_path, capsys):
    make(tmp_path, "m-1")
    make(tmp_path, "m-2", codes=("x",), hold="", visuals="")
    assert tnh.main([str(tmp_path / "m-*"), "--codes"]) == 0
    assert capsys.readouterr().out.split() == ["a", "d", "x"]
    assert tnh.main([str(tmp_path / "none-*"), "--codes"]) == 2


def test_repo_folders_with_hold_lists_are_consistent():
    """Every committed list names real notes, so a typo fails CI."""
    drafts = _ROOT / "workbench" / "drafts" / "notes"
    folders = sorted({p.parent for name in tnh.HOLD_FILES for p in drafts.glob(f"*/{name}")})
    for folder in tnh.load_folders([str(f) for f in folders]):
        assert not set(folder.free) & set(folder.held)
