"""Turn collected photos and maps into note images (NOTES-IMG-1, AUTHORING-GUIDE 9.8).

    python workbench/notes-gen/prepare_media.py workbench/drafts/notes/<folder>

Reads  <folder>/credits.csv  with the header
    card_code,section_key,key,file,credit,source_url,licence,alt,caption,kind
where `file` is a source image path relative to <folder> (JPEG, PNG, WebP, TIFF).

For each row it
  1. writes two WebP renditions under <folder>/media/, at the path the note will
     use in storage:
        media/notes/<card_code>/<key>.webp        full, at most 1,280 px wide and 300 KB
        media/notes/<card_code>/<key>.thumb.webp  thumbnail, at most 480 px wide and 60 KB
  2. puts an `image` block at the end of section `section_key` of
     <folder>/notes/<card_code>.json (or updates the block with that key in place).

Idempotent: a second run writes nothing. Every row is checked, every image
encoded and every changed note validated before the first file is written, so
an error leaves the folder as it was. Local only: it never uploads. Uploading
<folder>/media/notes/ to the `topic-note-media` bucket is an operator step, and
`scripts/load_topic_notes.py` refuses a note whose image is not there yet.
Exit code 0 = done, 1 = errors (nothing written), 2 = usage.
"""
import csv, io, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "app" / "backend"))
from app.content import topic_note_validator as vtn  # noqa: E402  (pure, no network)

COLUMNS = ["card_code", "section_key", "key", "file", "credit", "source_url", "licence", "alt", "caption", "kind"]
QUALITIES = (82, 76, 70, 64, 58, 52, 46, 40)
MIN_WIDTH = 160


def encode(img, max_width, max_bytes):
    """WebP bytes within both limits, and the (width, height) used. Never upscales."""
    from PIL import Image
    width = min(img.width, max_width)
    while width >= MIN_WIDTH or width == img.width:
        height = max(1, round(img.height * width / img.width))
        scaled = img if width == img.width else img.resize((width, height), Image.LANCZOS)
        for q in QUALITIES:
            buf = io.BytesIO()
            scaled.save(buf, "WEBP", quality=q, method=6)
            if buf.tell() <= max_bytes:
                return buf.getvalue(), (width, height)
        width = int(width * 0.85)
    raise ValueError(f"cannot fit {max_bytes} bytes even at {MIN_WIDTH} px wide")


def renditions(source):
    """(full bytes, thumbnail bytes, (width, height) of the full rendition)."""
    from PIL import Image, ImageOps
    with Image.open(source) as im:
        im = ImageOps.exif_transpose(im)
        img = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
    full, size = encode(img, vtn.IMAGE_FULL_MAX_WIDTH, vtn.IMAGE_FULL_MAX_BYTES)
    thumb, _ = encode(img, vtn.IMAGE_THUMB_MAX_WIDTH, vtn.IMAGE_THUMB_MAX_BYTES)
    return full, thumb, size


def block_for(row, size):
    b = {"type": "image", "key": row["key"], "asset": vtn.image_asset_path(row["card_code"], row["key"]),
         "alt": row["alt"], "caption": row["caption"], "credit": row["credit"],
         "source_url": row["source_url"], "licence": row["licence"],
         "width": size[0], "height": size[1], "kind": row["kind"]}
    return b


def inject(note, section_key, block):
    """Replace the image block with this key wherever it is, else append it to the section. False if no section."""
    def swap(blocks):
        for i, b in enumerate(blocks):
            if b.get("type") == "image" and b.get("key") == block["key"]:
                blocks[i] = block
                return True
            if b.get("type") == "subsection" and swap(b.get("blocks", [])):
                return True
        return False
    for s in note["sections"]:
        if swap(s["blocks"]):
            return True
    for s in note["sections"]:
        if s["key"] == section_key:
            s["blocks"].append(block)
            return True
    return False


def dumps(note):
    return json.dumps(note, ensure_ascii=False, indent=2)


def main(folder):
    folder = pathlib.Path(folder)
    credits = folder / "credits.csv"
    if not credits.exists():
        print(f"{credits} not found")
        return 2
    with open(credits, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != COLUMNS:
            print("credits.csv header must be: " + ",".join(COLUMNS))
            return 1
        rows = [{k: (v or "").strip() for k, v in r.items()} for r in reader]

    errs, seen, notes, originals, files = [], set(), {}, {}, {}
    for n, r in enumerate(rows, start=2):
        where = f"credits.csv line {n} ({r['card_code']}/{r['key']})"
        empty = [c for c in COLUMNS if not r[c]]
        if empty:
            errs.append(f"{where}: empty {', '.join(empty)}")
            continue
        if r["kind"] not in ("photo", "map"):
            errs.append(f"{where}: kind must be photo or map")
        if not r["source_url"].startswith("https://"):
            errs.append(f"{where}: source_url must be an https:// address")
        if (r["card_code"], r["key"]) in seen:
            errs.append(f"{where}: duplicate card_code and key")
        seen.add((r["card_code"], r["key"]))
        source = (folder / r["file"]).resolve()
        if folder.resolve() not in source.parents or not source.is_file():
            errs.append(f"{where}: source file {r['file']} not found inside the folder")
            continue
        path = folder / "notes" / f"{r['card_code']}.json"
        if r["card_code"] not in notes:
            if not path.exists():
                errs.append(f"{where}: {path} not found")
                continue
            originals[r["card_code"]] = path.read_text(encoding="utf-8")
            notes[r["card_code"]] = json.loads(originals[r["card_code"]])
        try:
            full, thumb, size = renditions(source)
        except Exception as exc:  # noqa: BLE001 - unreadable or unfittable image, reported per row
            errs.append(f"{where}: {r['file']}: {exc}")
            continue
        if not inject(notes[r["card_code"]], r["section_key"], block_for(r, size)):
            errs.append(f"{where}: no section {r['section_key']!r} in the note")
            continue
        out = folder / "media" / vtn.image_asset_path(r["card_code"], r["key"])
        files[out] = full
        files[out.with_name(pathlib.Path(vtn.image_thumb_path(out.name)).name)] = thumb

    for code, note in notes.items():
        for e in vtn.validate_note(note, f"{code}.json").errors:
            errs.append(f"{code}: {e}")
    if errs:
        for e in errs:
            print(e)
        print(f"{len(errs)} error(s). Nothing was written.")
        return 1

    written = 0
    for path, data in files.items():
        if not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            written += 1
    changed = 0
    for code, note in notes.items():
        text = dumps(note)
        if text != originals[code]:
            (folder / "notes" / f"{code}.json").write_text(text, encoding="utf-8")
            changed += 1
    print(f"{len(rows)} image(s): {written} rendition file(s) written, {changed} note(s) changed.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
