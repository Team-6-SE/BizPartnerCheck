# Notes and decisions on a check (S6.4)

## Decision

A checker can add a **note** and/or a **decision** (`APPROVED`, `REJECTED`, `ON_HOLD`) to a finished check run, so
the reasoning is documented next to the evidence.

- **Separate table `check_notes`** (migration `d1f6a3c82e47`): run, organisation, decision, text (max. 2,000
  characters), author (type, ID, name, e-mail from the sign-in token, cut to 255 / 320 characters like the run) and
  time. The evidence record ([evidence-records.md](evidence-records.md)) and its hash never change.
- **Append-only through the API:** there is no endpoint to change or delete a note. (Unlike the evidence record,
  there is no database trigger: notes are not evidence and are not hashed.)
- **Only on finished runs:** a decision needs a result. A running run gives `409 run_running`. A note needs a text
  or a decision (`422 empty_note`).
- **Roles:** like everywhere in the app (`require_business_role`), org admins and checkers may add notes, reviewers
  may only read them. Reviewers do not see the form; the backend refuses their `POST` with `403` anyway.
- **API tokens:** a note sent with an API token is stored with `author.type = "api_token"` and the token ID.

## API

- `GET /api/v1/runs/{run_id}/notes`: the notes, oldest first.
- `POST /api/v1/runs/{run_id}/notes` with `{"decision": "APPROVED", "text": "..."}` → `201` with the note.

Another organisation's run gives `404 run_not_found`.

## Web app and PDF

- The result screen (`/checks/{id}`, also the history detail view) shows the notes and, for org admins and
  checkers, a small form below the results.
- The PDF report ([pdf-report.md](pdf-report.md)) has a section "Notes and decisions" / "Notizen und
  Entscheidungen" with decision, time, author and text, marked as not part of the record. The hash printed is still
  the hash of the evidence record only.

## Tests

`tests/test_check_notes.py`
