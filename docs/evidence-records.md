# Evidence records (S6.1)

## Context

For an audit we must be able to prove what was checked, when, by whom and what the sources answered. Runs and
results were stored already ([check-runs.md](check-runs.md)), but nothing stopped a row from being changed, and
the overall result was only computed when read.

## Decision

Every finished run (`complete` or `incomplete`) gets one row in `evidence_records`. It is written in the same
transaction that finishes the run (`finish_run`, and `_close_interrupted` after a crash), so a finished run never
exists without its record. Code: `backend/app/checks/evidence.py`.

**What it holds:** record ID and time, run ID, status, sources, start and end time, who started it
(`{"type": "user", "id": "<Keycloak ID>"}`), the partner's inputs at that time (VAT number, FN, name, our own VAT
number), every result (status, retrieval time, list version, explanation, raw answer) and the overall result with
the disclaimer.

**Hash:** the record is saved as canonical JSON (sorted keys, no spaces, times in UTC like
`2026-11-28T09:00:04.000000Z`) in a text column, plus its SHA-256. Text and not JSONB, because JSONB can reformat
values and the hash is over the exact characters.

**Append-only:** like the security log ([security-log.md](security-log.md)), a trigger refuses every `UPDATE` and
`DELETE` on `evidence_records`. Deleting (retention) only works when the transaction allows it:

```sql
SET LOCAL bizpartnercheck.allow_evidence_delete = 'on';
```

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
- Only the Keycloak user ID is stored, not the name (comes with S6.2). API tokens don't exist yet.

## Tests

`tests/test_evidence_records.py`
