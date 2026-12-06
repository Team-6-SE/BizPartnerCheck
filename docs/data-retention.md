# Retention, export and deletion (S6.5)

## Retention

Checks are kept for **7 years** (Austrian retention period for business records, § 132 BAO), then deleted
automatically. Set `EVIDENCE_RETENTION_YEARS` to change it. It is one setting for the whole server, not per
organisation: the period follows from the law, not from a customer's preference, and a per-organisation value
would let an organisation shorten it below what it has to keep.

- **Job:** once a day while the API runs (`retention_schedule` in `backend/app/organization/data.py`, like the BMF
  import), first run one minute after the start. `RETENTION_INTERVAL_SECONDS` changes the interval, `0` switches it
  off (tests).
- **What is deleted:** check runs that **finished** before the cut-off (same day, 7 years ago), with their results,
  evidence records, notes and idempotency keys. Single-source results from before check runs existed count by their
  check time. Running runs and partners are never deleted by retention.
- **Evidence records** are append-only. The job deletes them through the one path the trigger allows
  (`SET LOCAL bizpartnercheck.allow_evidence_delete = 'on'`), switches it off again right after the statement, and
  never uses `TRUNCATE` (the trigger refuses it in any case).
- **Log:** the number of deleted runs, results, records and notes goes to the API log
  (`Retention (7 years, before 2019-12-06): deleted …`).
- The web app shows the period under **Organization → Settings → Data and retention**.

The security log has no retention job yet; that stays with the privacy concept (see security-log.md).

## Export

`GET /api/v1/organization/export?lang=en|de`, **org admins only** (`403` otherwise). One ZIP file:

| File | Content |
|---|---|
| `checks.json` | Every evidence record as stored: `canonical_json`, `content_hash` (SHA-256 of it, so each record can still be verified), the parsed `content` and the notes |
| `checks.csv` | One line per check: run, record, time, partner, status, overall level, results per source, who started it, latest decision, number of notes, hash (UTF-8 with BOM; cells starting with `=`, `+`, `-`, `@` get a `'`) |
| `reports/<day>_<run id>.pdf` | The PDF proof report of every check, with its notes, in the chosen language |

Only finished runs have a record, so a running run is not exported. Every export is written to the security log
(`DATA_EXPORTED`, `export: all_checks`, number of checks, language). Button: **Settings → Data and retention →
Export all checks**.

## Deleting the organisation

`POST /api/v1/organization/delete` with `{"confirm_name": "<exact organisation name>"}`, **org admins only**. It
cannot be undone; the web app asks to export first and to type the name.

1. The name must match (`422 delete_confirmation_mismatch`), no check may be running (`409`).
2. The organisation's users are read from Keycloak first: if Keycloak cannot be reached, nothing is deleted (`503`).
3. In one transaction: runs, results, evidence records, notes, partners, API tokens and the organisation's security
   log are deleted (`delete_organization_data`, the same function the platform admin's delete uses, SCRUM-50), then
   the organisation itself. One `ORGANIZATION_DELETED` event is kept, **not** tied to the organisation (its log is
   gone), with the admin, the organisation's ID and name and the numbers deleted.
4. Then the users' Keycloak accounts (including the admin's own) and the API token clients are removed. If that
   fails for an account, the data is already gone; the answer says how many accounts were not removed
   (`users_not_removed`), and a platform admin removes them.

The platform admin's delete (SCRUM-50) keeps its stricter rules (suspended first, no users, no tokens).

## Personal data we store (data minimisation review)

| Data | Where | Why it is needed | Kept until |
|---|---|---|---|
| Users: name, e-mail, roles, organisation | Keycloak | Sign-in, roles, inviting colleagues | User or organisation deleted |
| Who started a check: user ID, name, e-mail | `check_runs`, evidence record | Proof of who checked the partner (S6.1) | Retention / organisation deleted |
| Author of a note: ID, name, e-mail | `check_notes` | Who decided and why (S6.4) | Retention / organisation deleted |
| Who created / revoked an API token: ID, name, e-mail | `api_tokens` | Accountability for machine access | Organisation deleted |
| Security log: actor and subject e-mail, IP address | `security_events` | Detect and investigate misuse (S2.6) | Organisation deleted; no retention job yet |
| Partner: company name, VAT number, register number | `partners` | What is checked. For sole traders the company name is a person's name | Organisation deleted |
| Source answers: VIES name and address, HFU name and address | `check_results.raw_response`, evidence | Evidence of what the source said | Retention / organisation deleted |
| Firmenbuch: managing directors' and owners' names, roles, start dates | `check_results.raw_response`, evidence | Public register data shown as the check result. Birth dates, private addresses and citizenship in the extract are **not** stored (firmenbuch.md) | Retention / organisation deleted |
| GISA: name of the responsible person (gewerberechtlicher Geschäftsführer) | `check_results.raw_response`, evidence | Shows who holds the licence (GISA check) | Retention / organisation deleted |
| BMF list: names, addresses, dates of birth of listed individuals | `bmf_list_entries`; matched entries in the evidence | Public list (§ 8 SBBG). The date of birth tells apart individuals with the same name | Kept while on the list; removed entries are marked, not deleted |

Review result:

- No passwords, no payment data, no tracking or analytics are stored by the app; passwords stay in Keycloak.
- Every field above is used by a check, its proof or security. Nothing is stored "just in case".
- Open points for the privacy concept: a retention period for the security log (IP addresses), and whether removed
  BMF entries (with dates of birth) should be deleted after the retention period instead of only marked.

## Tests

`tests/test_data_retention.py`: old records are deleted and new ones stay, running runs stay, the trigger still
blocks `DELETE` and `TRUNCATE` afterwards, the export contains JSON, CSV and one PDF per check (DE and EN) of this
organisation only, the export is logged, non-admins get `403`, deleting needs the exact name, waits for running
checks, deletes nothing when Keycloak is down, and removes everything of this organisation only.
