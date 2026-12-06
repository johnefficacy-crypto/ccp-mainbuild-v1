"""Golden profiles of packs authored in waves (ELIG-PACK-WAVE), one module per pack.

Each module defines ``GOLDEN = {"<exam_slug>/<year>": {n: g(...), ...}}``;
``_pack_golden`` merges them into its own ``GOLDEN``. One module per pack keeps
each pack's PR free of edits to a shared file.
"""
