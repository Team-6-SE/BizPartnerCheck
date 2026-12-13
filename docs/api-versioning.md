# API versioning and deprecation (SCRUM-218, T7.3.4)

ERP software that calls our API is changed rarely and by other people. It must keep
working when we release a new version of BizPartnerCheck. These rules say what we may
change in a running API version and how we change everything else.

## The version is in the path

All endpoints start with **`/api/v1`**. The number changes only for a breaking change
(below). `info.version` in [`/api/v1/openapi.json`](developer-guide.md#7-the-reference)
is the release of BizPartnerCheck (e.g. `1.0.0`). It changes with every release and is
for support, not for clients to check.

## What can change in v1 at any time

These changes are not breaking. Clients must accept them, and we make them without notice
(they are listed in the [CHANGELOG](../CHANGELOG.md)):

- new endpoints
- new **optional** request fields and query parameters
- new fields in answers (clients must ignore fields they do not know)
- new values in open lists: source names (`VIES`, `BMF`, ... in `sources` and `results`),
  trade ids, security event types and error codes for a new situation
- new response headers
- longer or other texts in `message`, `summary` and `explanation` (programs use `code`,
  `status` and `level`, never the text)
- a higher request limit, longer validity of access tokens

## What is breaking

Breaking changes come only with a new version (`/api/v2`):

- removing or renaming an endpoint, a field or a query parameter
- changing the type, format or meaning of a field (e.g. a date becomes a date-time)
- a new **required** request field, or refusing a request that was accepted before
- new values in closed lists that clients decide on: the check `status`
  (`running`, `complete`, `incomplete`), the result `status` (`OK`, `FINDING`, `REVIEW`,
  `NOT_APPLICABLE`, `ERROR`) and the overall `level` (`GREEN`, `YELLOW`, `RED`)
- another HTTP status or error `code` for the same situation
- a lower request limit, another way to get an access token, another token scope

## How a new version comes

1. `/api/v2` is released **next to** `/api/v1`. Both run on the same server; an API token
   works for both.
2. From that day `/api/v1` is **deprecated**. Its answers carry the headers
   `Deprecation: @<unix time of the v2 release>` ([RFC 9745](https://www.rfc-editor.org/rfc/rfc9745))
   and `Sunset: <date>` ([RFC 8594](https://www.rfc-editor.org/rfc/rfc8594)), and its
   OpenAPI document marks every operation `deprecated: true`.
3. `/api/v1` keeps working for at least **6 months** after the v2 release. The CHANGELOG
   and the developer guide get a migration section, and the admins of every organisation
   with an active API token get an email on the release day and one month before the end.
4. After the sunset date `/api/v1` answers `410 api_version_retired`.

A single endpoint or field can also be deprecated inside v1 (e.g. when a better one is
added). It is marked `deprecated: true` in the OpenAPI document and keeps working until
v1 ends.

**Exception:** if a change is needed to close a security hole, we make it at once and
tell the organisations as soon as possible.

## Release numbers

The release number follows [Semantic Versioning](https://semver.org/) (see the
[CHANGELOG](../CHANGELOG.md)): a new API version is always a **major** release
(`2.0.0`), non-breaking API changes are minor or patch releases.

## For the team: before you merge

- Does the PR change anything in `/api/v1/openapi.json`? Compare it with `main`
  (`curl localhost:8000/api/v1/openapi.json`). Check every change against the two
  lists above. If it is breaking, it needs `/api/v2` (talk to the team first).
- New error code: add it to `app/api_docs/errors.py` (the tests fail otherwise).
- New field in an answer or request: update its example in `app/api_docs/examples.py`
  (the tests fail otherwise).
