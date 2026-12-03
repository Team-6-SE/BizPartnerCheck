# Find a company by name (S3.3, SCRUM-59)

## Context

A checker often knows only the name of a new partner, not its company register number (FN). Many
companies have similar names ("Muster Bau GmbH", "Muster Bau Holding GmbH", "Muster Bau KG"), so checking
the wrong one is easy. The user searches the company register by name and picks the right company; the app
never picks one on its own.

## Decision

**We search the Firmenbuch itself**, with the same JustizOnline "FBW-WebServices (HVD)", endpoint and API
key as the Firmenbuch check ([firmenbuch.md](firmenbuch.md)), but with the company search
(`SUCHEFIRMAREQUEST`) instead of an extract. No other source is needed, and a chosen match gives the FN the
Firmenbuch and GISA checks need. GISA can also search by name, but its key is personal and every query is
logged under that person's name ([gisa.md](gisa.md)), so it is not used for searching.

Code: `backend/app/partners/name_search.py`. Nothing of the search is stored; it only fills the form.

**Request** (SOAP 1.2, `X-API-KEY` header, namespace `ns://firmenbuch.justiz.gv.at/Abfrage/SucheFirmaRequest`):

| Field | Value | Why |
|---|---|---|
| `FIRMENWORTLAUT` | the name as typed, without `*` | wildcards could turn a short name into half the register |
| `EXAKTESUCHE` | `false` | also finds other spellings ("Mueller" / "Müller") |
| `SUCHBEREICH` | `1` | registered and deleted companies, no branches |
| `GERICHT`, `RECHTSFORM`, `RECHTSEIGENSCHAFT`, `ORTNR` | empty | not filtered |

**Answer:** one `ERGEBNIS` per company with `FNR`, `STATUS` (empty for a current company), `NAME`, `SITZ`,
`RECHTSFORM` (`CODE`, `TEXT`) and `GERICHT` (`CODE`, `TEXT`). We show name, FN, seat and legal form, current
companies first. Deleted companies are shown too, marked "Deleted", so the user sees why the one they
remember is not current, but they cannot be chosen. At most 25 matches; with more the screen asks for a longer name.

## API

`GET /api/v1/register-search?name=Muster Bau` (checker, reviewer, org admin):

```json
{
  "name": "Muster Bau",
  "matches": [
    { "register_number": "345678k", "name": "Muster Bau GmbH", "seat": "St. Pölten",
      "legal_form": "Gesellschaft mit beschränkter Haftung", "court": "Landesgericht St. Pölten",
      "status": "active" }
  ],
  "unclear": false,
  "truncated": false,
  "fake": false
}
```

- `unclear: true` when more than one **current** company matches. The screen shows "Unclear" until the user
  has chosen one (acceptance criterion 3). Even a single match is not taken automatically.
- `422 name_too_short`: fewer than 3 characters (wildcards do not count).
- `503 register_search_not_set_up`: no `FIRMENBUCH_API_KEY` and no fake. The user can still type the FN.
- `503 register_search_failed`: the register did not answer in time, answered with a fault, or with
  something we do not understand. Never an empty list in that case: "no company found" must be a real answer.

## Screen

**New Check** (`/checks/new`) starts with "Find the company by name". Each current match has a "Use this
company" button (deleted and former entries have none); the chosen one fills the company register number and the name (acceptance criterion 2). The VAT
number is not in the search answer, so it stays as typed. Then **Run check** starts all checks through the
Check API ([check-api.md](check-api.md)): a partner the organisation already has is found by its number, a
new one is added.

## Settings

The same as the Firmenbuch check: `FIRMENBUCH_API_KEY`, `FIRMENBUCH_BASE_URL`, `FIRMENBUCH_TIMEOUT_SECONDS`.
`FIRMENBUCH_ADAPTER=fake-ok` (or `fake-finding`) answers from a small list of test companies (search for
"Muster Bau" to get several matches), `fake-timeout` and `fake-malformed` give the two errors.

## To verify with the real key

The request and answer follow a description of the interface, not a real call. With the key, try a few
searches (a unique name, a common one such as "Bau", a deleted company) and check:

1. Whether HVD allows `SUCHEFIRMAREQUEST` at all with our token, and whether it needs the SOAP 1.2 envelope
   and `X-API-KEY` header like the extract.
2. The exact `STATUS` texts for deleted and historical entries (we look for "gelöscht"/"Löschung").
3. Whether `NAME` can come as several elements (we join them) and how the FN is written (we normalise
   "58468 h" to `58468h`).
4. How many hits the register returns for a common name, and whether it answers with a fault when there are
   too many.
