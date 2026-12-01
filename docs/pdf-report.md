# PDF proof report (S6.3)

## Decision

`GET /api/v1/runs/{run_id}/report.pdf?lang=de|en` (default `en`) returns the proof report of a finished run. The
web app has a **Download PDF** button with a language choice on the result screen (`/checks/{id}`).

The PDF is made **only from the evidence record** ([evidence-records.md](evidence-records.md)), never from the
partner or the current rules, so it always shows what was saved. It contains the record ID, the hash, the times,
who started the run, the partner, the overall result, every result with source and time, and the disclaimer.

- **Languages:** headings and status words are translated (`Befund (FINDING)`). Texts from the record
  (explanations, summary) are printed as stored, in English. The German report adds the German disclaimer.
- **Times** are written for people, in UTC like the record: `28.11.2026, 18:00 UTC` (DE) and
  `28 Nov 2026, 18:00 UTC` (EN). Seconds are left out; the exact times stay in the record and its hash.
- **Who started the check:** name and e-mail from the record (`Anna Muster (anna@example.com)`). Only if both are
  missing (a token without them) the user ID is shown.
- **Changed record:** if the hash does not match, the API answers `409 evidence_tampered` and makes no PDF.
- **Same rules as the run endpoints:** other organisations' runs give `404`.
- Every download is written to the security log (`DATA_EXPORTED`), like the CSV export.

Library: `fpdf2`. Font: DejaVu Sans (`backend/app/reports/fonts/`, free licence), because the built-in PDF fonts
cannot print names like "Łódź".

## Tests

`tests/test_report_pdf.py` reads the text back from the PDF (`pypdf`) and compares it with the record, in German
and English.
