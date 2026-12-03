# API tokens (SCRUM-57, S7.1)

ERP or accounting software calls the BizPartnerCheck API with an **API token** instead of
a person's sign-in. Organisation admins create, list and revoke tokens on
**Settings → API Tokens**.

## How a token works

A token is its own **Keycloak client** (OAuth 2.0 client credentials). The software:

1. gets an access token from Keycloak with the client ID and secret:

   ```bash
   curl -s -X POST "http://localhost:8080/realms/bizpartnercheck/protocol/openid-connect/token" \
     -d grant_type=client_credentials \
     -d client_id=api-token-<id> \
     -d client_secret=<secret>
   ```

2. calls the API with it, exactly like the web app:

   ```bash
   curl -s http://localhost:8000/api/v1/partners -H "Authorization: Bearer <access_token>"
   ```

Access tokens live **5 minutes**; the software then asks Keycloak for a new one.
The API checks them with the same code as for people (`app/auth.py`).

### How the API recognises a token

Keycloak refuses to let our service account add protocol mappers (extra claims such as an
audience) to the clients it creates (`403`). So the access tokens of an API token carry
only what Keycloak always adds:

| Claim | Value | Used for |
|---|---|---|
| `azp` | `api-token-<id>` (the client ID) | finding the row in `api_tokens` |
| `realm_access.roles` | `checker` or `reviewer` | what the software may do |

`app/auth.py` accepts a correctly signed token from our realm that is not addressed to
this API **only** if `azp` is `api-token-<uuid>`. It then looks the ID up in `api_tokens`
and takes the **organisation from that row**; any organisation claim in the token is
ignored. Tokens of other clients without our audience stay refused (`invalid_token`).

## Access ("scope")

| Scope in the UI | Role | May |
|---|---|---|
| Run checks and read results | `checker` | everything a checker may: partners, checks, history, PDF |
| Read only | `reviewer` | only read (GET) |

A token never gets `org-admin`: it cannot manage users, tokens or settings.

## Endpoints (organisation admins only)

| Method | Path | What |
|---|---|---|
| `GET` | `/api/v1/api-tokens` | all tokens of the organisation, newest first, also revoked and expired ones |
| `POST` | `/api/v1/api-tokens` | create: `{"name": "SAP", "scope": "checker", "expires_in_days": 90}` (1–365, default 90) |
| `POST` | `/api/v1/api-tokens/{id}/revoke` | revoke; calling it twice is harmless |

- The answer to `POST /api-tokens` contains `client_secret` and `token_url`. **The secret is
  shown only once**: it is not stored by BizPartnerCheck and cannot be shown again. If it is
  lost, revoke the token and create a new one.
- The list shows name, scope, creator, creation date, expiry, last use and status
  (`active`, `expired`, `revoked`). "Last use" is updated at most once a minute.
- An organisation can have at most **20 active tokens** (`409 too_many_tokens`).
- Creating and revoking are written to the **security log** (`API_TOKEN_CREATED`,
  `API_TOKEN_REVOKED`), without the secret.

## Revoked and expired tokens are refused at once

An access token is signed by Keycloak and valid for up to 5 minutes, so its signature alone
cannot show that the token was revoked a second ago. Therefore the API looks up
`api_token_id` in the table `api_tokens` **on every request** and answers `401` when the
token

- does not exist or belongs to another organisation (`token_revoked`),
- is revoked (`token_revoked`), or
- is past its expiry date (`token_expired`).

Revoking also deletes the Keycloak client, so no new access tokens are issued for it. If
Keycloak is down at that moment, the token is refused anyway; revoking it again later
removes the client.

## Keycloak setup

The API creates the clients with the service account it already uses for registration and
user management (`bizpartnercheck-registration`). Creating clients needs its
realm-management role **`manage-clients`**, which is in the realm file.

**Keycloak only reads the realm file on its first start.** On an existing Keycloak (your
laptop, staging), add the role once, otherwise creating a token answers
`503 token_service_unavailable`:

1. Keycloak Admin → realm **bizpartnercheck** → **Clients** → `bizpartnercheck-registration`
2. Tab **Service accounts roles** → **Assign role** → filter **Client roles**
3. Select `realm-management` **manage-clients** → **Assign**

## Deleting an organisation

A platform admin can only delete an organisation whose API tokens are all revoked
(`409 organization_has_api_tokens`), so no Keycloak client is left behind. The rows of the
revoked tokens are deleted with the organisation.

## Using a token

Starting checks and fetching results, with idempotency keys and a request limit per
token, is described in [check-api.md](check-api.md) (SCRUM-54, S7.2).
