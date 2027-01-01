# Developer guide: connect your software to BizPartnerCheck (SCRUM-216, T7.3.2)

This guide is for developers of ERP or accounting software (SAP, BMD, DATEV, your own)
who want to check a business partner without a person clicking in the app. Follow the
steps in order; at the end your software starts a check, waits for it and reads the
result. A complete working script is in
[`backend/examples/check_client.py`](../backend/examples/check_client.py) (step 9).

Everything you need to call is plain HTTPS with JSON. The examples use `curl` in Git Bash
or a Linux/macOS shell and Python.

## 1. What you need

| What | Where you get it |
|---|---|
| **Base URL** of the server | e.g. `https://staging.example.com` (locally `http://localhost:8000`) |
| **API token**: client ID, client secret and token URL | An organisation admin creates it in the app: **Settings → API Tokens → New token** |

When you create the token:

- **Scope "Run checks and read results"** (`checker`) is what an integration needs.
  "Read only" (`reviewer`) cannot start checks.
- **The secret is shown only once.** Copy it into your software's secret store right
  away. If it is lost, revoke the token and create a new one.
- Tokens expire (1 to 365 days, default 90). Note the date and create the next token
  before it ends.

Put the values into environment variables for the next steps:

```bash
export BPC_BASE_URL="https://staging.example.com"
export BPC_TOKEN_URL="https://auth.staging.example.com/realms/bizpartnercheck/protocol/openid-connect/token"
export BPC_CLIENT_ID="api-token-2a3b4c5d-..."
export BPC_CLIENT_SECRET="..."
```

## 2. Get an access token

Your software exchanges the client ID and secret for a short-lived **access token**
(OAuth 2.0 client credentials):

```bash
ACCESS=$(curl -s -X POST "$BPC_TOKEN_URL" \
  -d grant_type=client_credentials \
  -d client_id="$BPC_CLIENT_ID" -d client_secret="$BPC_CLIENT_SECRET" \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

The answer also has `expires_in` (seconds, normally 300). Use the same access token for
all requests and get a new one shortly before it expires, or when the API answers `401`.
Do not ask for a new token for every request.

Send it with every request:

```
Authorization: Bearer <access token>
```

## 3. Test the connection

```bash
curl -s "$BPC_BASE_URL/api/v1/me" -H "Authorization: Bearer $ACCESS"
```

```json
{"id": "9f8e7d6c-...", "email": null, "name": "API token: SAP", "roles": ["checker", "default-roles-bizpartnercheck"]}
```

`401` means the access token is missing, expired or the API token was revoked;
`403 forbidden` means the token has the wrong scope.

## 4. Start a check

Send the numbers your software knows about the partner:

```bash
curl -s -X POST "$BPC_BASE_URL/api/v1/checks" \
  -H "Authorization: Bearer $ACCESS" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: erp-order-4711" \
  -d '{"vat_number": "ATU12345678", "company_register_number": "123456a", "company_name": "Muster Bau GmbH"}'
```

- Send a **VAT number**, an Austrian **company register number** (FN), or both. The
  partner is found in your organisation by its numbers, or created
  (`partner_created: true`; `company_name` is used only then). Alternatively send
  `{"partner_id": "..."}` for a partner you already know.
- Optional: `"required_trades": ["baumeister"]` (ids from `GET /api/v1/trades`). The
  result then says for each trade whether the partner holds an active licence in GISA.
- **Always send an `Idempotency-Key`**, e.g. the id of the order or job in your
  software. If your request times out and you send it again with the same key and
  body, you get the same check back (`200`) instead of a second one.

The answer comes at once, with `202 Accepted`, while the sources are asked in the
background:

```json
{
  "check_id": "6f1c2a3b-...",
  "partner_id": "3f2b6c1e-...",
  "status": "running",
  "partner_created": true,
  "links": {
    "self": "/api/v1/checks/6f1c2a3b-...",
    "partner": "/api/v1/partners/3f2b6c1e-...",
    "history": "/api/v1/history?partner_id=3f2b6c1e-...",
    "report_pdf": "/api/v1/runs/6f1c2a3b-.../report.pdf"
  },
  "run": { "status": "running", "results": [], "overall": null, "...": "..." }
}
```

Store `check_id` with your order: it is the reference for the result and the report.

## 5. Wait for the result

Ask for the check (`links.self`) every 2 seconds until `status` is no longer `running`:

```bash
curl -s "$BPC_BASE_URL/api/v1/checks/<check_id>" -H "Authorization: Bearer $ACCESS"
```

| `status` | Meaning |
|---|---|
| `running` | Sources are still being asked. Ask again in 2 seconds. |
| `complete` | Every source answered. |
| `incomplete` | At least one source could not be asked (not reachable, too slow). The other results are there. |

A check normally takes a few seconds; the server gives up on a slow source after
30 seconds, so a check never stays `running` for long. Stop waiting after about
2 minutes and show an error.

While a check of the same partner is still running, starting another one gives you the
running check instead of a new one.

## 6. Read the result

When the check has finished, `run.overall` holds the traffic light:

| `run.overall.level` | Meaning | Suggested action in your software |
|---|---|---|
| `GREEN` | No source found a problem. | Continue. |
| `YELLOW` | Something could not be confirmed, or a person must review it. | Hold for a person to look at the check. |
| `RED` | A source found a problem (e.g. VAT number not valid, partner on the BMF list of fake companies). | Block and tell a person. |

`run.overall.summary` explains the level in one or two sentences, and
`run.overall.disclaimer` must be shown with it: the result is information, the decision
stays with your user.

`run.results` has one entry per source (`VIES`, `BMF`, `HFU`, `FIRMENBUCH`, `GISA`) with
its `status` (`OK`, `FINDING`, `REVIEW`, `NOT_APPLICABLE`, `ERROR`) and a `message` for
people. More sources can be added later, so do not fail on a source name you do not know.
`run.required_licences` has the answer for each trade you sent.

To keep proof of the check, download the PDF report (`lang=de` for German):

```bash
curl -s -o report.pdf "$BPC_BASE_URL/api/v1/runs/<check_id>/report.pdf?lang=de" \
  -H "Authorization: Bearer $ACCESS"
```

Texts for people (`message`, `summary`, error messages) are German when you send
`Accept-Language: de`.

## 7. The reference

Every endpoint with its fields, examples and error codes:

- **OpenAPI 3.1 document:** `$BPC_BASE_URL/api/v1/openapi.json` (no token needed). Most
  languages can generate a client from it (e.g. `openapi-generator`).
- **Interactive documentation:** `$BPC_BASE_URL/api/v1/docs`. Click **Authorize**, paste
  an access token from step 2, and try the endpoints.

For an integration you normally need only the two endpoints of the tag **check API**
and the PDF report.

## 8. Errors and retries

Every error has the same body:

```json
{"detail": {"code": "invalid_vat_format", "message": "'ATU1234' is not a valid AT VAT number. ...", "field": "vat_number"}}
```

Your software decides by the HTTP status and `code`; show `message` to people. `field`
names the request field that is wrong, when there is one.

| Status | What happened | What to do |
|---|---|---|
| `401` | Access token missing, expired (`token_expired`), or API token revoked (`token_revoked`) | Get a new access token once and repeat. If it still fails, the API token is revoked or expired: ask the admin for a new one. |
| `403` | Wrong scope (`forbidden`), or the organisation's subscription is suspended (`organization_suspended`) | Do not repeat; tell an admin. |
| `404` | Partner or check not found (also for ids of other organisations) | Do not repeat. |
| `409` | Not possible now: `partner_archived`, `partner_mismatch` (the two numbers belong to two different partners, do not match the stored partner, or one of them is not stored for it yet), `idempotency_key_reused` (same key, other body) | Do not repeat; a person fixes the data in the app. |
| `422` | Invalid request: `missing_identifier`, `invalid_vat_format`, `invalid_register_number_format`, `unknown_trade`, `invalid_request` | Do not repeat; fix the data. |
| `429` | More than 60 requests per minute with this API token (`rate_limited`) | Wait the seconds in the `Retry-After` header, then repeat. |
| `503` | Temporarily not available (`check_queue_unavailable`, `database_unavailable`, `auth_unavailable`) | Repeat after a few seconds, with growing pauses (2, 4, 8, 16 s). |
| no answer | Network problem or timeout | Repeat with the **same Idempotency-Key**: you never start a check twice. |

The OpenAPI document lists the possible codes of every endpoint. New codes can be added
in later releases, so treat an unknown code like the others of its status.

## 9. Example client

[`backend/examples/check_client.py`](../backend/examples/check_client.py) does steps 2 to
8: access token (renewed before it expires), start with an Idempotency-Key, polling,
retries after `429` and `503`, and the PDF report. It needs only Python 3.10 or newer, no
packages.

```bash
# with the four BPC_* variables from step 1
python backend/examples/check_client.py --vat ATU12345678 --name "Muster Bau GmbH" \
  --trade baumeister --idempotency-key erp-order-4711 --pdf report.pdf
```

```
Started check 6f1c2a3b-... (running).
Check 6f1c2a3b-... for partner 3f2b6c1e-...: complete
Overall: GREEN  No problems were found by VIES, the BMF list, the HFU list, the Firmenbuch and GISA.
  VIES        OK              VIES confirms that this VAT number is valid.
  ...
Report saved to report.pdf.
```

Run `python backend/examples/check_client.py --help` for all options. The tests in
`backend/tests/test_example_client.py` run it against the API on every build.

## 10. Versions and changes

All paths start with `/api/v1`. We add endpoints, optional fields and fields in answers
within v1 at any time, so **ignore fields you do not know**. Breaking changes come only
with `/api/v2`, which runs next to v1 for at least 6 months. Details:
[api-versioning.md](api-versioning.md). Changes are listed in the
[CHANGELOG](../CHANGELOG.md).

## 11. Before you go live

- [ ] The secret is in a secret store, not in code or logs.
- [ ] One access token is reused until shortly before it expires.
- [ ] Every start sends an Idempotency-Key that is the same when the same order is sent again.
- [ ] Polling waits 2 seconds between requests and stops after about 2 minutes.
- [ ] `429` waits for `Retry-After`; `503` and network errors are repeated with pauses.
- [ ] `RED` and `YELLOW` reach a person, with `summary` and `disclaimer`.
- [ ] Unknown fields, source names and error codes do not break your software.
- [ ] Somebody knows when the API token expires and creates the next one in time.

More detail on single topics: [check-api.md](check-api.md) (the check endpoints,
idempotency, request limit), [api-tokens.md](api-tokens.md) (how tokens work and are
revoked), [overall-result.md](overall-result.md) (how the traffic light is decided).
