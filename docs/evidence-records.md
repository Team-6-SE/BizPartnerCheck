# Evidence records (S6.1)

## Context

For an audit we must be able to prove what was checked, when, by whom and what the sources answered. Runs and
results were stored already ([check-runs.md](check-runs.md)), but nothing stopped a row from being changed, and
the overall result was only computed when read.

## Decision

Every finished run (`complete` or `incomplete`) gets one row in `evidence_records`. It is written in the same
transaction that finishes the run (`finish_run`, and `_close_interrupted` after a crash), so a finished run never
exists without its record. Code: `backend/app/checks/evidence.py`.

**What it holds:** record ID and time, run ID, status, sources, start and end time, who started it, the partner's
inputs at that time (VAT number, FN, name, our own VAT number), every result (status, retrieval time, list version,
explanation, raw answer) and the overall result with the disclaimer.

**Who started it:** `{"type": "user", "id": "<Keycloak ID>", "name": "Anna Muster", "email": "anna@example.com"}`.
Name and e-mail are only in the token when the run starts, but the record is written when it finishes (often by the
worker, which has no token). So `start_run` saves them on the run (`check_runs.started_by_name`,
`started_by_email`) and the record copies them from there. They are part of the hash, and `/verify` compares them
with the run like the other run fields. They are empty for a token without name or e-mail. Keycloak does not limit
the name, so `start_run` cuts both to the column length (255 and 320 characters) instead of failing.

**Hash:** the record is saved as canonical JSON (sorted keys, no spaces, times in UTC like
`2026-11-28T09:00:04.000000Z`) in a text column, plus its SHA-256. Text and not JSONB, because JSONB can reformat
values and the hash is over the exact characters.

**Append-only:** like the security log ([security-log.md](security-log.md)), a row trigger refuses every `UPDATE`
and `DELETE` on `evidence_records`. `TRUNCATE` does not fire row triggers, so a second, statement trigger
(`evidence_records_no_truncate`) refuses it too. Deleting single rows (retention) only works when the transaction
allows it; `TRUNCATE` stays refused even then:

```sql
SET LOCAL bizpartnercheck.allow_evidence_delete = 'on';
```

**What the hash proves:** the hash is stored in the same row as the content. It catches changes made by mistake or
through the app (and the trigger blocks those anyway). It does **not** protect against someone with database access:
they could allow deleting, delete a record, insert a new one with a recomputed hash, and change `check_results` to
match, and `/verify` would say `valid`. Later improvements: a hash chain per organisation (each record also hashes the
previous one, so a removed or replaced record breaks the chain), and printing the hash on the PDF report (S6.3), so
the customer keeps a copy outside our database.

**Verify:** computes the SHA-256 again, and compares the run and results in the record with `check_runs` and
`check_results` (those tables have no trigger yet). Inputs and the overall result are not compared, because the
partner can be edited and the rules changed later.

## API

- `GET /api/v1/runs/{run_id}/evidence`: the record, its hash and `canonical_json` (the exact text that was hashed,
  so anyone can check it).
- `GET /api/v1/runs/{run_id}/evidence/verify`: `valid`, `hash_valid`, `matches_stored_run`, both hashes and
  `differences` (e.g. `["results"]`).

Other organisations' runs, running runs and runs from before this feature give `404 evidence_not_found`.

## Not done yet

- Runs that finished before the migration have no record.
- The single-source check endpoints (`POST /partners/{id}/checks/vies`, `bmf`, `hfu`, `firmenbuch`, `gisa`) store
  results without a run, so they get no evidence record. Removing them is a follow-up.
- API tokens don't exist yet. Their runs will need their own `type` (e.g. `api_token`) in `started_by`.
- The check history branch (S6.2) adds `started_by_name` too. The migration uses `ADD COLUMN IF NOT EXISTS`, so
  the order of merging does not matter, but the branch merged second must point its migration at the other one
  (one Alembic head).

## Tests

`tests/test_evidence_records.py`
