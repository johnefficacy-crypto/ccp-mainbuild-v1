"""Competition packs (EI-VC-3, decisions VC-D11..VC-D14).

One JSON pack per (exam, cycle, source PDF) carries the cutoff / vacancy rows an
operator read out of one official document, each populated value with exactly
one primary evidence entry (page + verbatim quote). ``models`` is the format,
``linter`` checks a pack against its source text, ``importer`` stages / commits /
reviews it. Text normalisation and quote matching are the eligibility packs'
(``app.exam_eligibility.packs.text``), imported, not copied.
"""
