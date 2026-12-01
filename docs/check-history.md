# Check history (S6.2 / SCRUM-47)

Every check run of the organisation in one list, with filters, and a read-only detail view, so a
reviewer can find an earlier check and show it to an auditor quickly.

## API

`GET /api/v1/history` lists the runs, newest first, in pages (`page`, `page_size` up to 100, default 20):

```json
{
  "items": [{
    "id": "05e1…", "partner_id": "d830…",
    "company_name": "Elektro Huber KG", "vat_number": "ATU23456789", "company_register_number": null,
    "partner_archived": false,
    "status": "complete", "sources": ["VIES", "BMF", "HFU"],
    "started_at": "2026-11-28T17:40:00Z", "finished_at": "2026-11-28T17:40:04Z",
    "started_by": "6b1f…", "started_by_name": "Anna Muster",
    "overall_level": "GREEN", "overall_summary": "No problems were found by VIES, the BMF list and the HFU list."
  }],
  "total": 28, "page": 1, "page_size": 20, "total_pages": 2
}
```

| Filter | Finds runs … |
|---|---|
| `partner_id` | of one partner (the partner's history) |
| `partner` | whose partner's company name contains the term |
| `identifier` | whose partner's VAT or company register number contains the term, normalised like the partner search (`atu 1234`, `FN 123456a`) |
| `date_from`, `date_to` | started at or after `date_from` and before `date_to`. Times with time zone; a time without one is UTC. The web app sends the user's local midnight, so "From 1 Nov to 30 Nov" covers both whole days. `date_from` not before `date_to` gives `422 invalid_date_range` |
| `overall` | with this overall result; repeat it for several (`overall=RED&overall=YELLOW`). Running runs have none |
| `started_by` | started by this user (Keycloak user ID) |

All filters can be combined. Runs of archived partners stay in the history. Every query is filtered by
the organisation in the token; another organisation's partner ID simply finds nothing.

`GET /api/v1/history/users` lists everyone who started a run in the organisation (`id`, `name`), for the
"Checked by" filter. It reads the runs themselves, so it works for every role and needs no Keycloak call.

Both endpoints are open to the roles that can read (org-admin, checker, reviewer).

### Who started a run

Runs store the user's name and e-mail from the token when they start (`started_by_name`,
`started_by_email`, added with the evidence records in SCRUM-38). The history shows the name, or the e-mail
when the token had no name; renaming a user later does not change old runs. Runs from before these
columns are shown as "Unknown user". Migration `b7d2e9c4a1f0` adds the index for the user filter.

## The overall result in SQL

The overall result is not stored; it is computed from the stored results with the current rules
(`app/checks/overall.py`, [overall-result.md](overall-result.md)). Loading every run to filter by it in
Python would not scale, so `overall_ranks` in `app/checks/history.py` writes the same rules as SQL: the
organisation's results are grouped by run once (worst level, "nothing applied", number of answered
sources), and a source without a result counts as YELLOW. The `OVERALL_LEVEL_*` settings are applied there
too.

`test_sql_overall_rank_matches_the_rules` compares both for every combination of statuses under several
settings, so the two cannot drift apart. The text shown in the list (`overall_summary`) still comes from the
Python function.

**Why not a correlated subquery per run?** It is just as correct, but PostgreSQL estimates it as expensive
and switches on JIT compilation, which cost about 1.7 s the first time. The grouped version takes about
60 ms for 10,000 runs.

## Speed

Acceptance criterion: the list loads within 2 seconds for 10,000 records.
`tests/test_history_performance.py` stores 10,000 runs of 1,000 partners and times every filter through the
API (only on request, it writes a lot):

```powershell
$env:RUN_PERFORMANCE_TESTS="1"; uv run pytest tests/test_history_performance.py -s
```

Measured locally: 10–20 ms without the overall filter, about 65 ms with it. Indexes:
`(organization_id, started_at)` and `(partner_id, started_at)` (already there) and
`(organization_id, started_by)` (new).

## Web app

- **History** (`/checks`): the table with all filters. The filters are in the address
  (`/checks?overall=RED&from=2026-11-01`), so a filtered list can be bookmarked or sent to a colleague.
  Text filters wait 300 ms after the last key press. While a run on the page is
  still running, the page reloads every 3 s until it has its result. A date range that ends before it starts
  is not sent; the page explains it instead.
- **Detail view** (`/checks/{id}`): the existing result screen. For a finished run it says that the stored
  result cannot be changed, when it finished and who started it. Nothing on it edits the run.
  **Check again** starts a new run and opens it; the old one stays as it was. Reviewers do not see the
  button (the backend refuses them anyway).
- **Partner history**: "All check runs" on the partner page and "Partner history" on the result screen
  open `/checks?partner_id=…`.
