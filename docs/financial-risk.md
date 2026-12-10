# Financial risk indicator (S8.2)

Every check run can show a **financial risk indicator** next to the result: whether the
partner's latest annual statement (Jahresabschluss) shows signs of financial trouble, with the
figures and the year of that statement.

Like every risk hint (E8) it is **information only**: it never changes the overall traffic light,
the run status or the list of sources ([overall-result.md](overall-result.md)).

## The indicator

| State | When | Shown as |
|---|---|---|
| `RISK` | At least one rule below applies | "Signs of financial risk", with one line per rule |
| `NO_SIGNS` | A statement was found and no rule applies | "No signs of financial risk" |
| `NO_DATA` | No statement, or it could not be looked up | "No data". **Never** shown as low risk |

`NO_DATA` says why in `no_data_reason`:

- `no_statement`: the source has no statement for the company
- `no_register_number`: the partner has no company register number (FN)
- `not_austrian`: the partner's VAT number is not Austrian
- `source_failed`: the source failed or did not answer within the run's time limit

## Rules

| Code | Rule | Setting (default) |
|---|---|---|
| `NEGATIVE_EQUITY` | Equity is below zero | – |
| `LOW_EQUITY_RATIO` | Equity / total assets is below the threshold (equal is fine) | `FINANCIAL_EQUITY_RATIO_MIN_PERCENT` (8, the URG reorganisation threshold) |
| `LATE_FILING` | The statement was filed after balance sheet date + deadline | `FINANCIAL_FILING_DEADLINE_MONTHS` (9, UGB § 277) |
| `MISSING_FILING` | The next statement is overdue: balance sheet date + 12 months + deadline has passed and there is no newer statement | `FINANCIAL_FILING_DEADLINE_MONTHS` |

The thresholds are settings in `.env` / the deployment, not code. A wrong value (not a number,
ratio outside 0–100, deadline outside 1–36 months) stops the API start with a clear message.
The thresholds used are stored with every indicator, so an old run keeps showing the rules it was
made with after a setting changes.

## Where it comes from

`backend/app/financials/`:

- `source.py`: the data access. `FinancialStatementSource` is the interface every provider
  implements: `latest_statement(register_number)` returns the newest statement (fiscal year,
  balance sheet date, filing date, equity, total assets, currency) or `None`. An exception means
  "could not be asked" and gives `NO_DATA`.
- `indicator.py`: the rules, the thresholds and the stored result (`FinancialIndicator`).
- `sample_statements.json`: sample statements for the fake source.

When a run starts, the statement is looked up at the same time as the sources. The indicator is
stored on the run (`check_runs.financial_indicator`) when it finishes, and is part of the evidence
record, so `GET /api/v1/runs/{id}/evidence/verify` covers it and the PDF report prints it.

## Settings

```env
FINANCIALS_SOURCE=fake                      # empty (default): runs have no indicator
FINANCIAL_EQUITY_RATIO_MIN_PERCENT=8
FINANCIAL_FILING_DEADLINE_MONTHS=9
```

Without `FINANCIALS_SOURCE` the API answers `financial_indicator: null`, the result screen and the
PDF have no financial section, and evidence records stay exactly as before.

## Fake source and sample data

`FINANCIALS_SOURCE=fake` reads `sample_statements.json`. The figures are **invented**; every
indicator from it has `"fake": true` and `"source": "FAKE"`, and the screen and the PDF say
"Sample data, not real figures".

| FN | Sample | Indicator |
|---|---|---|
| `123456a` | 2025: equity 1,250,000, total assets 4,800,000 (26.0 %), filed in time | `NO_SIGNS` |
| `234567b` | 2025: equity −85,000, total assets 640,000 | `RISK`: negative equity, low ratio |
| `345678c` | 2025: equity 52,000, total assets 1,000,000 (5.2 %), filed 14.11.2026 | `RISK`: low ratio, late filing |
| `456789d` | Latest statement 2023 | `RISK`: missing filing |
| any other | – | `NO_DATA` (`no_statement`) |

## Still open

- **No real data source.** The Firmenbuch adapter reads only the short extract (Kurzinformation),
  which has no figures. A real provider (e.g. the Firmenbuch document extract with the filed
  statement, or a commercial data provider) still has to be chosen; it then only needs a new
  `FinancialStatementSource` and a value for `FINANCIALS_SOURCE`.
- Small companies file a shortened balance sheet; whether a provider gives equity and total
  assets for them has to be checked when the source is chosen.
