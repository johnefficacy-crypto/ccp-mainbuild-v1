#!/usr/bin/env python3
r"""Which topic notes in a drafts folder are free to activate (NOTES-HOLD-1).

Files only: no database access, no network, and nothing is written. The loader
stores every note pending and inactive; activation is a separate Content Studio
step. This script is the check to run BEFORE that step.

A folder holds its notes in ``notes/`` and its holds in two plain lists, one
card_code per line (blank lines and lines starting with ``#`` are ignored):

  hold.txt          dated facts still waiting for the fact check
  hold-visuals.txt  a requested photo or map that does not exist yet

A note is free when it is on neither list. To release a note, delete its line.

    python scripts/topic_note_holds.py workbench/drafts/notes/upsc-mains-*
    python scripts/topic_note_holds.py workbench/drafts/notes/upsc-mains-gs2 --codes
    python scripts/topic_note_holds.py workbench/drafts/notes/upsc-mains-* --check CODE [CODE ...]

Default: a count per folder, then every held note with its reason.
``--codes``: only the free card_codes, one per line (counts go to stderr).
``--check``: refuse unless every CODE is a note in the folders and is free.

Fails closed: a missing list, a list entry that matches no note (a typo would
otherwise release the note it meant), an unreadable note or a duplicate
card_code stops the run, and no free list is printed. A folder that needs no
hold of one kind carries an empty file.

Exit code 0 = ok, 1 = ``--check`` refused a code, 2 = usage / input error.
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

HOLD_FILES = {
    "hold.txt": "fact check",
    "hold-visuals.txt": "photo or map",
}


class HoldError(Exception):
    """Operator-facing input problem; nothing can be called free."""


@dataclass
class Folder:
    path: Path
    codes: list[str]
    # card_code -> reasons, in HOLD_FILES order
    held: dict[str, list[str]] = field(default_factory=dict)

    @property
    def free(self) -> list[str]:
        return [c for c in self.codes if c not in self.held]


def _read(path: Path) -> str:
    try:
        # utf-8-sig: a list saved from Windows may start with a byte-order mark
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise HoldError(f"{path}: cannot read: {exc}") from exc


def read_hold_list(path: Path) -> list[str]:
    lines = (line.strip() for line in _read(path).splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def read_codes(folder: Path) -> list[str]:
    files = sorted((folder / "notes").rglob("*.json"))
    if not files:
        raise HoldError(f"{folder}: no notes/*.json")
    codes = []
    for f in files:
        try:
            note = json.loads(_read(f))
        except json.JSONDecodeError as exc:
            raise HoldError(f"{f}: not valid JSON: {exc}") from exc
        code = note.get("card_code") if isinstance(note, dict) else None
        if not isinstance(code, str) or not code.strip():
            raise HoldError(f"{f}: no card_code")
        codes.append(code)
    return codes


def load_folder(folder: Path) -> Folder:
    out = Folder(folder, read_codes(folder))
    known = set(out.codes)
    for name, reason in HOLD_FILES.items():
        path = folder / name
        if not path.is_file():
            raise HoldError(f"{path}: missing (use an empty file when nothing is held)")
        for code in dict.fromkeys(read_hold_list(path)):
            if code not in known:
                raise HoldError(f"{path}: {code!r} matches no note in this folder")
            out.held.setdefault(code, []).append(reason)
    return out


def expand(paths: list[str]) -> list[Path]:
    """Expand ``*`` here too: PowerShell passes it through unexpanded."""
    out: list[Path] = []
    for p in paths:
        matches = sorted(glob.glob(p)) if glob.has_magic(p) else [p]
        if not matches:
            raise HoldError(f"{p}: matches no folder")
        out.extend(Path(m).resolve() for m in matches)
    return list(dict.fromkeys(out))


def load_folders(paths: list[str]) -> list[Folder]:
    folders = [load_folder(p) for p in expand(paths)]
    seen: dict[str, Path] = {}
    for f in folders:
        for code in f.codes:
            if code in seen:
                raise HoldError(f"card_code {code!r} appears twice: {seen[code]} and {f.path}")
            seen[code] = f.path
    return folders


def counts(folders: list[Folder]) -> str:
    lines = [f"{f.path.name}: {len(f.codes)} notes, {len(f.held)} held, {len(f.free)} free" for f in folders]
    lines.append(
        f"total: {sum(len(f.codes) for f in folders)} notes, "
        f"{sum(len(f.held) for f in folders)} held, {sum(len(f.free) for f in folders)} free"
    )
    return "\n".join(lines)


def check(folders: list[Folder], codes: list[str]) -> int:
    known = {c for f in folders for c in f.codes}
    held = {c: reasons for f in folders for c, reasons in f.held.items()}
    refused = 0
    for code in dict.fromkeys(codes):
        if code not in known:
            print(f"REFUSED  {code}: not a note in these folders")
        elif code in held:
            print(f"REFUSED  {code}: held for {', '.join(held[code])}")
        else:
            print(f"free     {code}")
            continue
        refused += 1
    if refused:
        print(f"\n{refused} code(s) refused. Do not activate them.")
    return 1 if refused else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="List the topic notes that are free to activate. Reads files only.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("folders", nargs="+", help="drafts folders (each with notes/, hold.txt, hold-visuals.txt)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--codes", action="store_true", help="print only the free card_codes")
    mode.add_argument("--check", nargs="+", metavar="CODE", help="refuse unless every CODE is free")
    args = p.parse_args(argv)

    try:
        folders = load_folders(args.folders)
    except HoldError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.check:
        return check(folders, args.check)
    if args.codes:
        for f in folders:
            for code in f.free:
                print(code)
        print(counts(folders), file=sys.stderr)
        return 0
    print(counts(folders))
    for f in folders:
        for code in f.codes:
            if code in f.held:
                print(f"  held  {code}: {', '.join(f.held[code])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
