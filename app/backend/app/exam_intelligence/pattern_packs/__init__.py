"""Exam pattern packs (PATTERN-DATA-1, decisions D9, D10).

One JSON pack per (exam, cycle, source notification) carries the exam pattern an
operator read out of the official notification: per phase the total questions,
marks, time and negative marking, and per section the same plus the subject(s)
its questions sit in. Every populated value carries exactly one evidence entry
(page + verbatim quote), as competition packs do.

``models`` is the format, ``linter`` checks a pack against its source text,
``normalise`` turns negative marking into the signed per-question string the
mock engine reads, ``importer`` stages / checks / commits / reviews a pack and
``routes`` exposes it to ``scripts/pattern_pack.ps1``. Text normalisation and
quote matching are the eligibility packs' (``app.exam_eligibility.packs.text``),
imported, not copied.
"""
