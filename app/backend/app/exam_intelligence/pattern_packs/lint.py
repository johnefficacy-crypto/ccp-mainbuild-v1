"""``python -m app.exam_intelligence.pattern_packs.lint <pack.json> [...]``

Prints one JSON report per pack and exits non-zero when any pack has an error.
``--phases`` gives the cycle's live phase slugs (else they are not checked, with
a ``phase_unverified`` warning). ``--write-schema <path>`` writes the pack JSON
Schema instead.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.exam_intelligence.pattern_packs.linter import REPO_ROOT, lint_pack, pack_sha256
from app.exam_intelligence.pattern_packs.models import pack_json_schema


def lint_file(path: Path, *, repo_root: Path, phase_slugs=None) -> dict:
    raw_bytes = path.read_bytes()
    try:
        raw = json.loads(raw_bytes.decode("utf-8-sig"))
    except ValueError as exc:
        return {"ok": False, "pack": str(path), "errors": [
            {"code": "schema_invalid", "path": "", "message": f"not JSON: {exc}"}], "warnings": []}
    report = lint_pack(raw, repo_root=repo_root, phase_slugs=phase_slugs)
    return {"pack": str(path), "pack_sha256": pack_sha256(raw_bytes), **report}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.exam_intelligence.pattern_packs.lint")
    parser.add_argument("packs", nargs="*", type=Path)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT,
                        help="directory the pack's source paths are relative to")
    parser.add_argument("--phases", default=None, help="comma-separated live phase slugs of the cycle")
    parser.add_argument("--write-schema", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.write_schema is not None:
        args.write_schema.write_text(json.dumps(pack_json_schema(), indent=2) + "\n", encoding="utf-8")
        return 0
    if not args.packs:
        parser.error("give at least one pack file")
    slugs = None if args.phases is None else [s.strip() for s in args.phases.split(",") if s.strip()]
    reports = [lint_file(p, repo_root=args.repo_root, phase_slugs=slugs) for p in args.packs]
    json.dump(reports[0] if len(reports) == 1 else reports, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if all(r["ok"] for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
