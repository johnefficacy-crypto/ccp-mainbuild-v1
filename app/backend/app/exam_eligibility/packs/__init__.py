"""Eligibility rule packs (ELIG-3).

One JSON pack per exam cycle carries every eligibility rule an operator's
agent read out of a notification, each with the page it came from and a
verbatim evidence quote. ``models`` is the format, ``linter`` checks a pack
against its source text, ``importer`` stages / commits / reviews it.
"""
