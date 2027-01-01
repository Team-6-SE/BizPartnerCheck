# Check API for ERP software (SCRUM-54, S7.2)

ERP software (SAP, BMD, DATEV, ...) can check a business partner without a person
clicking in the app: it sends the partner's numbers, gets a check id back at once and
asks for the result a few seconds later. The check is the same as the "Check" button:
same sources, same overall result, same history entry and PDF report.

New here? Start with the step-by-step [developer guide](developer-guide.md); the full
reference with examples and error codes is the OpenAPI document at `/api/v1/openapi.json`
(interactive: `/api/v1/docs`). Versioning rules: [api-versioning.md](api-versioning.md).

You need an API token with scope **checker** to start checks (scope **reviewer** can
only read them). How to create one and get an access token: [api-tokens.md](api-tokens.md).
A signed-in user (checker or org admin) can call the same endpoints.

## Endpoints

| Method | Path                    | What it does                                     |
|--------|-------------------------|--------------------------------------------------|
| POST   | `/api/v1/checks`        | find or create the partner, start a check -> 202 |
| GET    | `/api/v1/checks/{id}`   | status and results of a check                    |

Every response has the same shape:

```json
{
  "check_id": "6f1c...",
  "partner_id": "b2a4...",
  "status": "running",
  "partner_created": true,
  "links": {
    "self": "/api/v1/checks/6f1c...",
    "partner": "/api/v1/partners/b2a4...",
    "history": "/api/v1/history?partner_id=b2a4...",
    "report_pdf": "/api/v1/runs/6f1c.../report.pdf"
  },
  "run": { "...": "the run exactly as GET /api/v1/runs/{id} returns it" }
}
```

`status` is `running`, then `complete` or `incomplete`. `run.overall` holds the traffic
light and its reasons once the check has finished. The PDF link works once the check has
finished.

## Which partner is checked

Send **either** `partner_id` (a partner you already know) **or** its numbers:

```json
{ "vat_number": "ATU12345678", "company_register_number": "FN 123456a", "company_name": "ACME GmbH" }
```

Optional: `"required_trades": ["baumeister", "elektrotechnik"]` (ids from `GET /api/v1/trades`). The run then
shows for each trade whether the partner holds an active GISA licence (`run.required_licences`, see
[required-licences.md](required-licences.md)). For the Idempotency-Key the order of the trades makes no
difference: the same trades in another order are the same request.

- The numbers are normalised and validated as in the app (`422` with the field when one
  is invalid, `missing_identifier` when there is none).
- A partner of your organisation with that VAT number or company register number is
  checked. When there is none, it is created (`partner_created: true`); `company_name`
  is used only then.
- `409 partner_mismatch` when the two numbers belong to two different partners, a
  number contradicts the one stored for the partner, or the partner is stored without
  one of the numbers sent (otherwise the sources for that number would be left out
  silently). Fix the data in the app; the API
  never changes the numbers of a partner.
- `409 partner_archived` for an archived partner, `404 partner_not_found` for an
  unknown `partner_id`, `422 ambiguous_partner` for `partner_id` together with numbers.

While a check of the partner is still running, a new request returns that check instead
of starting another one.

## Idempotency-Key

Networks fail: the ERP may not know whether its request arrived. Send a header

```
Idempotency-Key: erp-order-4711
```

with any unique string (at most 255 characters), for example the id of the order or
of the ERP job.

- Same key and same body again: the **same check** is returned (`200` instead of
  `202`), nothing new is started. This holds for good, not only for a few minutes.
- Same key with a different body: `409 idempotency_key_reused`.
- A request that fails (422, 404, 409) does not use up the key.
- Keys belong to the organisation: two organisations can use the same key.

Without the header every request starts a new check (once the previous one is finished).

## Request limit

Each API token may send **60 requests per minute** (all endpoints together, counted per
calendar minute in the database, so it holds across several API processes). Above that
the API answers `429 rate_limited` with a `Retry-After` header in seconds. Signed-in
users are not limited.

Change the limit with `API_TOKEN_RATE_LIMIT` in `.env` (`0` switches it off). Polling a
check every 2 seconds uses 30 requests per minute.

## Example (Git Bash or Linux)

```bash
ACCESS=$(curl -s -X POST "$TOKEN_URL" \
  -d grant_type=client_credentials -d client_id="$CLIENT_ID" -d client_secret="$CLIENT_SECRET" \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST http://localhost:8000/api/v1/checks \
  -H "Authorization: Bearer $ACCESS" -H "Content-Type: application/json" \
  -H "Idempotency-Key: erp-order-4711" \
  -d '{"vat_number": "ATU12345678", "company_name": "ACME GmbH"}'

curl -s http://localhost:8000/api/v1/checks/<check_id> -H "Authorization: Bearer $ACCESS"
curl -s -o report.pdf http://localhost:8000/api/v1/runs/<check_id>/report.pdf -H "Authorization: Bearer $ACCESS"
```

The access token lives 5 minutes; get a new one with the same call when it expires.

A complete client in Python (token renewal, polling, retries, PDF):
[`backend/examples/check_client.py`](../backend/examples/check_client.py).

## Data

- `api_idempotency_keys`: organisation, key, SHA-256 of the body, check run.
- `api_token_usage`: requests per token and minute; older minutes are deleted on the
  next request of the token.

Migration `b8d4f2a16e68`. Deleting an organisation deletes its keys too.
