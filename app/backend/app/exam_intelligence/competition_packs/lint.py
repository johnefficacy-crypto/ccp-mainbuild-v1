"""``python -m app.exam_intelligence.competition_packs.lint <pack.json> [...]``

Prints one JSON report per pack and exits non-zero when any pack has an
error. ``--categories`` gives the active reservation category codes (else they
are checked for shape only, with a ``category_unverified`` warning).
``--write-schema <path>`` writes the pack JSON Schema instead.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.exam_intelligence.competition_packs.linter import REPO_ROOT, lint_pack, pack_sha256
from app.exam_intelligence.competition_packs.models import pack_json_schema


def lint_file(path: Path, *, repo_root: Path, category_codes=None) -> dict:
    raw_bytes = path.read_bytes()
    try:
        raw = json.loads(raw_bytes.decode("utf-8-sig"))
    except ValueError as exc:
        return {"ok": False, "pack": str(path), "errors": [
            {"code": "schema_invalid", "path": "", "message": f"not JSON: {exc}"}], "warnings": []}
    report = lint_pack(raw, repo_root=repo_root, category_codes=category_codes)
    return {"pack": str(path), "pack_sha256": pack_sha256(raw_bytes), **report}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.exam_intelligence.competition_packs.lint")
    parser.add_argument("packs", nargs="*", type=Path)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT,
                        help="directory the pack's source paths are relative to")
    parser.add_argument("--categories", default=None,
                        help="comma-separated active reservation category codes")
    parser.add_argument("--write-schema", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.write_schema is not None:
        args.write_schema.write_text(json.dumps(pack_json_schema(), indent=2) + "\n", encoding="utf-8")
        return 0
    if not args.packs:
        parser.error("give at least one pack file")
    codes = None if args.categories is None else [c.strip() for c in args.categories.split(",") if c.strip()]
    reports = [lint_file(p, repo_root=args.repo_root, category_codes=codes) for p in args.packs]
    json.dump(reports[0] if len(reports) == 1 else reports, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if all(r["ok"] for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
