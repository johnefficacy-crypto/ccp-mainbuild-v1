"""NOTES-IMG-1 — the notes kit: IMG helper, the visual allowance in
check_mains.py, the offline preview, and prepare_media.py (renditions, block
injection, idempotency, all-or-nothing on error)."""
from __future__ import annotations

import copy
import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.content import topic_note_validator as vtn

_ROOT = Path(__file__).resolve().parents[4]
KIT = _ROOT / "workbench" / "notes-gen"
EXEMPLAR = KIT / "exemplars" / "gs2-gov-citizens-charters.json"
FIXTURE = Path(__file__).resolve().parents[1] / "content" / "fixtures" / "topic_note" / "fin-tvm-annuities.json"
CODE = "fin-tvm-annuities"
HEADER = ["card_code", "section_key", "key", "file", "credit", "source_url", "licence", "alt", "caption", "kind"]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"notes_kit_{name}", KIT / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check_mains = _load("check_mains")
prepare_media = _load("prepare_media")


def _image(card_code: str, key: str = "charter-board") -> dict:
    return {"type": "image", "key": key, "asset": f"notes/{card_code}/{key}.webp",
            "alt": "A citizens' charter board at a district office",
            "caption": "Standards and timelines are posted where the service is given.",
            "credit": "Department of Administrative Reforms and Public Grievances",
            "width": 1280, "height": 853, "kind": "photo"}


# ─── IMG helper ─────────────────────────────────────────────────────────────

def test_img_helper_builds_a_valid_block():
    notes_lib = _load("notes_lib")
    block = notes_lib.IMG(CODE, "rbi-building", "photo", "Front of the RBI central office",
                          "Where the policy rate is announced.", "Reserve Bank of India", 1280, 853,
                          source_url="https://www.rbi.org.in/", licence="GODL-India")
    note = json.loads(FIXTURE.read_text(encoding="utf-8"))
    note["sections"][0]["blocks"].append(block)
    rep = vtn.validate_note(note)
    assert rep.ok, rep.errors
    assert block["asset"] == f"notes/{CODE}/rbi-building.webp"
    with pytest.raises(AssertionError):
        notes_lib.IMG(CODE, "k2", "chart", "alt text", "caption", "credit", 10, 10)


# ─── check_mains: allowance ─────────────────────────────────────────────────

def _allowance_errors(note: dict, requests: int = 0) -> list[str]:
    return [e for e in check_mains.check(note, requests) if "allowance" in e or "open the note" in e]


def _mains_note(images: int) -> dict:
    note = json.loads(EXEMPLAR.read_text(encoding="utf-8"))
    for s in note["sections"]:
        s["blocks"] = [b for b in s["blocks"] if b["type"] != "svg_figure"]
    for i in range(images):
        note["sections"][1]["blocks"].append(_image(note["card_code"], f"img-{i}"))
    return note


def test_exemplar_baseline_has_no_allowance_error():
    assert _allowance_errors(json.loads(EXEMPLAR.read_text(encoding="utf-8"))) == []


def test_images_within_the_allowance_pass_and_over_it_fail():
    assert _allowance_errors(_mains_note(2)) == []
    [err] = _allowance_errors(_mains_note(3))
    assert "3 image" in err and "allowance is 2" in err


def test_images_count_together_with_drawn_figures():
    note = _mains_note(2)
    note["sections"][2]["blocks"].append({
        "type": "svg_figure", "key": "flow", "alt": "a flow", "caption": "what to notice",
        "svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><line x1="0" y1="0" x2="1" y2="1"/></svg>'})
    [err] = _allowance_errors(note)
    assert "1 drawn + 2 image" in err


def test_a_fulfilled_request_is_counted_once_and_open_requests_still_count():
    assert _allowance_errors(_mains_note(2), requests=2) == []   # both requests now images
    assert _allowance_errors(_mains_note(1), requests=2) == []   # one image, one still open
    [err] = _allowance_errors(_mains_note(1), requests=3)
    assert "1 image + 2 requested" in err


def test_geography_topics_allow_three():
    note = _mains_note(3)
    note["topic_ref"]["topic_name"] = check_mains.GEO_TOPICS[0]
    assert _allowance_errors(note) == []


def test_an_image_must_not_open_the_note():
    note = _mains_note(0)
    note["sections"][0]["blocks"].insert(0, _image(note["card_code"]))
    assert any("must not open the note" in e for e in _allowance_errors(note))


def test_image_metadata_does_not_count_as_note_words():
    block = _image("x-card")
    block.update(source_url="https://darpg.gov.in/a/b", licence="GODL-India")
    counted = " ".join(check_mains.texts(block))
    for hidden in ("notes/x-card", "Department of Administrative", "GODL", "https://", "photo"):
        assert hidden not in counted
    assert block["caption"] in counted


# ─── prepare_media ──────────────────────────────────────────────────────────

Image = pytest.importorskip("PIL.Image")


def _source(path: Path, size: tuple[int, int], noisy: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if noisy:  # hard to compress: forces the quality and size search
        import random
        rnd = random.Random(7)
        img = Image.frombytes("RGB", size, bytes(rnd.getrandbits(8) for _ in range(size[0] * size[1] * 3)))
    else:
        img = Image.new("RGB", size)
        px = img.load()
        for x in range(size[0]):
            for y in range(size[1]):
                px[x, y] = (x * 255 // size[0], y * 255 // size[1], (x + y) % 256)
    img.save(path, quality=92)


def _folder(tmp_path: Path, rows: list[dict], header: list[str] | None = None) -> Path:
    folder = tmp_path / "upsc-gs1-art"
    (folder / "notes").mkdir(parents=True)
    (folder / "notes" / f"{CODE}.json").write_text(
        json.dumps(json.loads(FIXTURE.read_text(encoding="utf-8")), ensure_ascii=False, indent=2), encoding="utf-8")
    with open(folder / "credits.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header or HEADER, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return folder


def _row(**over) -> dict:
    row = {"card_code": CODE, "section_key": "rates", "key": "rbi-building", "file": "sources/rbi.jpg",
           "credit": "Reserve Bank of India", "source_url": "https://www.rbi.org.in/", "licence": "GODL-India",
           "alt": "Front of the Reserve Bank of India central office",
           "caption": "The central office in Mumbai, where the policy rate is announced.", "kind": "photo"}
    row.update(over)
    return row


def _snapshot(folder: Path) -> dict[str, tuple[bytes, int]]:
    return {str(p.relative_to(folder)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in sorted(folder.rglob("*")) if p.is_file()}


def _note(folder: Path) -> dict:
    return json.loads((folder / "notes" / f"{CODE}.json").read_text(encoding="utf-8"))


def test_prepare_media_writes_two_webp_renditions_within_limits_and_injects_the_block(tmp_path, capsys):
    folder = _folder(tmp_path, [_row()])
    _source(folder / "sources" / "rbi.jpg", (2400, 1600))
    assert prepare_media.main(folder) == 0
    assert "2 rendition file(s) written, 1 note(s) changed" in capsys.readouterr().out

    full = folder / "media" / "notes" / CODE / "rbi-building.webp"
    thumb = folder / "media" / "notes" / CODE / "rbi-building.thumb.webp"
    with Image.open(full) as f, Image.open(thumb) as t:
        assert (f.format, t.format) == ("WEBP", "WEBP")
        assert f.size == (1280, 853) and t.size == (480, 320)
    assert full.stat().st_size <= 300 * 1024 and thumb.stat().st_size <= 60 * 1024

    note = _note(folder)
    rates = next(s for s in note["sections"] if s["key"] == "rates")
    assert rates["blocks"][-1] == {
        "type": "image", "key": "rbi-building", "asset": f"notes/{CODE}/rbi-building.webp",
        "alt": _row()["alt"], "caption": _row()["caption"], "credit": "Reserve Bank of India",
        "source_url": "https://www.rbi.org.in/", "licence": "GODL-India",
        "width": 1280, "height": 853, "kind": "photo",
    }
    assert vtn.validate_note(note).ok
    # The storage path is the path under media/, so an upload is a straight copy.
    assert (folder / "media" / rates["blocks"][-1]["asset"]) == full


def test_prepare_media_is_idempotent(tmp_path, capsys):
    folder = _folder(tmp_path, [_row(), _row(key="mint-street", section_key="perpetuity", kind="map",
                                             file="sources/map.png")])
    _source(folder / "sources" / "rbi.jpg", (1600, 1000))
    _source(folder / "sources" / "map.png", (900, 1200))
    assert prepare_media.main(folder) == 0
    first = _snapshot(folder)
    capsys.readouterr()

    assert prepare_media.main(folder) == 0
    assert "0 rendition file(s) written, 0 note(s) changed" in capsys.readouterr().out
    assert _snapshot(folder) == first  # same bytes, and no file was rewritten
    note = _note(folder)
    images = [b for s in note["sections"] for b in s["blocks"] if b["type"] == "image"]
    assert [b["key"] for b in images] == ["mint-street", "rbi-building"]  # one block each, never duplicated


def test_prepare_media_updates_a_block_in_place_when_the_credits_change(tmp_path):
    folder = _folder(tmp_path, [_row()])
    _source(folder / "sources" / "rbi.jpg", (1600, 1000))
    assert prepare_media.main(folder) == 0
    before = _note(folder)
    position = [b["type"] for b in next(s for s in before["sections"] if s["key"] == "rates")["blocks"]]

    with open(folder / "credits.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADER, lineterminator="\n")
        w.writeheader()
        w.writerow(_row(caption="Mint Street, Mumbai: the bank's central office since 1981."))
    assert prepare_media.main(folder) == 0
    after = _note(folder)
    rates = next(s for s in after["sections"] if s["key"] == "rates")
    assert [b["type"] for b in rates["blocks"]] == position
    assert rates["blocks"][-1]["caption"].startswith("Mint Street")


def test_prepare_media_never_upscales_and_fits_a_hard_image_under_the_byte_limits(tmp_path):
    folder = _folder(tmp_path, [_row(), _row(key="small", file="sources/small.jpg")])
    _source(folder / "sources" / "rbi.jpg", (1800, 1400), noisy=True)
    _source(folder / "sources" / "small.jpg", (300, 200))
    assert prepare_media.main(folder) == 0
    base = folder / "media" / "notes" / CODE
    assert (base / "rbi-building.webp").stat().st_size <= 300 * 1024
    assert (base / "rbi-building.thumb.webp").stat().st_size <= 60 * 1024
    with Image.open(base / "small.webp") as f, Image.open(base / "small.thumb.webp") as t:
        assert f.size == (300, 200) and t.size == (300, 200)
    blocks = {b["key"]: b for s in _note(folder)["sections"] for b in s["blocks"] if b["type"] == "image"}
    assert (blocks["small"]["width"], blocks["small"]["height"]) == (300, 200)
    with Image.open(base / "rbi-building.webp") as f:
        assert (blocks["rbi-building"]["width"], blocks["rbi-building"]["height"]) == f.size
        assert f.size[0] <= 1280


@pytest.mark.parametrize("bad, message", [
    ({"section_key": "no-such-section"}, "no section 'no-such-section'"),
    ({"file": "sources/missing.jpg"}, "not found inside the folder"),
    ({"file": "../outside.jpg"}, "not found inside the folder"),
    ({"kind": "chart"}, "kind must be photo or map"),
    ({"source_url": "http://rbi.org.in/"}, "source_url must be an https:// address"),
    ({"credit": ""}, "empty credit"),
    ({"alt": ""}, "empty alt"),
    ({"licence": ""}, "empty licence"),
    ({"card_code": "no-such-card"}, "not found"),
    ({"key": "repo-rate"}, "duplicate key 'repo-rate'"),   # collides with a figure key
])
def test_prepare_media_error_writes_nothing(tmp_path, capsys, bad, message):
    folder = _folder(tmp_path, [_row(key="good-one", file="sources/rbi.jpg"), _row(**bad)])
    _source(folder / "sources" / "rbi.jpg", (800, 600))
    _source(tmp_path / "outside.jpg", (80, 60))
    before = _snapshot(folder)
    assert prepare_media.main(folder) == 1
    out = capsys.readouterr().out
    assert message in out and "Nothing was written." in out
    assert _snapshot(folder) == before
    assert not (folder / "media").exists()


def test_prepare_media_rejects_a_wrong_header_and_a_duplicate_row(tmp_path, capsys):
    folder = _folder(tmp_path, [{k: v for k, v in _row().items() if k != "licence"}],
                     header=[h for h in HEADER if h != "licence"])
    assert prepare_media.main(folder) == 1
    assert "header must be" in capsys.readouterr().out

    folder2 = _folder(tmp_path / "b", [_row(), _row()])
    _source(folder2 / "sources" / "rbi.jpg", (800, 600))
    assert prepare_media.main(folder2) == 1
    assert "duplicate card_code and key" in capsys.readouterr().out
    assert not (folder2 / "media").exists()


def test_prepare_media_without_credits_csv_is_a_usage_error(tmp_path):
    (tmp_path / "notes").mkdir()
    assert prepare_media.main(tmp_path) == 2


# ─── render.py: offline preview ─────────────────────────────────────────────

def test_preview_embeds_the_local_thumbnail_and_links_nothing_external_for_it(tmp_path):
    folder = _folder(tmp_path, [_row()])
    _source(folder / "sources" / "rbi.jpg", (1600, 1000))
    assert prepare_media.main(folder) == 0
    out = tmp_path / "preview.html"
    res = subprocess.run([sys.executable, str(KIT / "render.py"), str(folder / "notes"), "Preview", str(out)],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    html = out.read_text(encoding="utf-8")
    assert 'src="data:image/webp;base64,' in html
    assert 'width="1280" height="800" loading="lazy"' in html
    assert _row()["caption"] in html and "Reserve Bank of India · GODL-India" in html
    assert "rbi.org.in" not in html  # the source URL is never hot-linked


def test_preview_without_the_media_folder_shows_caption_and_a_missing_note(tmp_path):
    folder = _folder(tmp_path, [])
    note = _note(folder)
    note["sections"][0]["blocks"].append({**_image(CODE, "rbi-building")})
    (folder / "notes" / f"{CODE}.json").write_text(json.dumps(note, ensure_ascii=False, indent=2), encoding="utf-8")
    out = tmp_path / "preview.html"
    res = subprocess.run([sys.executable, str(KIT / "render.py"), str(folder / "notes"), "Preview", str(out)],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    html = out.read_text(encoding="utf-8")
    assert "<img" not in html
    assert f"Image not in media/: notes/{CODE}/rbi-building.webp" in html
    assert _image(CODE)["caption"] in html
