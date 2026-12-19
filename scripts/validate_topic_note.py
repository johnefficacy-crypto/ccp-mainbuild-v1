#!/usr/bin/env python3
"""Validate ccp.topic_note/v1 notes — thin CLI (NOTES-1, decision Q1).

The single implementation is ``app/backend/app/content/topic_note_validator.py``;
the schema is ``app/backend/app/content/schemas/topic_note.v1.json``. This file
only puts the backend on ``sys.path`` (the repo-root scripts pattern, as in
``scripts/regenerate_exam_coverage.py``) and delegates. It holds no validation
logic of its own.

Usage:
  python scripts/validate_topic_note.py NOTE_OR_DIR [...] [--previous OLD.json]
                                         [--mcqs MCQS.json] [--today YYYY-MM-DD] [--json]
Exit code 0 = no errors (warnings allowed), 1 = errors, 2 = usage / unreadable input.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))


def main(argv: list[str] | None = None) -> int:
    try:
        from app.content.topic_note_validator import main as _main
    except ImportError as exc:  # pragma: no cover - environment problem, not input
        print(f"cannot import the topic-note validator: {exc}", file=sys.stderr)
        return 2
    return _main(argv)


if __name__ == "__main__":
    sys.exit(main())
