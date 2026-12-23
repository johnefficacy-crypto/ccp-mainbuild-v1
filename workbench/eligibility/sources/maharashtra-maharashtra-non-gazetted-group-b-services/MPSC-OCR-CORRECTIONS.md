# MPSC OCR copies — what was done (2026-12-23)

Source files (official, MPSC, Marathi scans, no text layer):
| File | Advt | sha256 of official file |
|---|---|---|
| mpsc-rajyaseva-2025.pdf | 132/2025 — महाराष्ट्र नागरी सेवा राजपत्रित, गट-अ व गट-ब संयुक्त पूर्व परीक्षा - २०२६ (prelims 31 May 2026) | 5f0a65c7d98ae269b81392110c5e2b80a1d2ba89a0bf4c588b9acaf730d090aa |
| mpsc-group-b-2026.pdf | 011/2026 — महाराष्ट्र गट-ब (अराजपत्रित) सेवा संयुक्त पूर्व परीक्षा - २०२६ (prelims 14 Jun 2026, 552 posts) | 69ed095c7b4ce2a0d5d7ef2db2220cfa78be2937487dc72d630898577d6c3533 |

Processing:
1. OCR: ocrmypdf 17.15.1, Tesseract 5.3.4, `mar` (tessdata_best) + `eng`, sandwich renderer, 400 dpi. Page images are unchanged; an invisible text layer was added.
2. OCR reads running text accurately but NOT bordered tables (digits in table cells come out as junk).
3. The eligibility tables were transcribed by hand from the page images and added as extra invisible text lines,
   each prefixed `[CCP-TRANSCRIBED …]` (the garbled OCR of the same table is left in place, unchanged):
   - Rajyaseva p1: advt no. / exam name / prelims date. p4 (para 7.2.1): minimum and maximum age table — every column.
   - Group B p1: advt no. / exam / date / 552 posts. p5 (para 6.2.1): age table for ASO, STI (row 1–2) and PSI (row 3), every column;
     p5 (para 6.3.2): PSI physical standards table (men/women).
4. Server-parity check (pypdf 6.13.3): every page extracts 2,000–7,000 characters, mostly Devanagari; all transcribed lines extract verbatim.

Rules for authoring and verification:
- Age limits, PSI physical standards and the advt numbers must be quoted ONLY from `[CCP-TRANSCRIBED …]` lines.
- Everything else (qualification, Marathi knowledge, final-year rule, age reckoning dates, relaxation prose, PwBD 40%) quotes the OCR text.
- Operator verifying the pack: for every rule quoting a CCP-TRANSCRIBED line, open the PDF page image and confirm the figure.
- Known OCR noise outside tables: paragraph numbers sometimes misread (e.g. "9.2.2" for ७.२.२) — do not quote paragraph numbers as values.

OCR copies: mpsc-rajyaseva-2025-ocr.pdf (sha256 9d458261…bc2d), mpsc-group-b-2026-ocr.pdf (sha256 b184bb38…a59a).
