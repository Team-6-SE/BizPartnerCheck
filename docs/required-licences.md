# Required licences (S4.7, SCRUM-52)

## Context

The GISA check ([gisa.md](gisa.md)) lists every licence of a partner. For a job the question is narrower:
does the partner hold the licence **this job** needs? A building firm without "Baumeister" is a problem
for a construction job, but not for a delivery. The user says which trades the job needs; the result shows
for each one whether it is held, so a missing licence is obvious at a glance.

## Decision

**Catalogue.** `backend/app/checks/licences.py` lists 20 regulated trades (reglementierte Gewerbe,
§ 94 GewO 1994) a checker typically needs for construction, building services, staffing, security and
transport: Baumeister, Holzbau-Meister, Elektrotechnik, Gas- und Sanitärtechnik, Heizungstechnik,
Lüftungstechnik, Kälte- und Klimatechnik, Dachdecker, Spengler, Tischler, Maler und Anstreicher, Platten- und
Fliesenleger, Glaser, Metalltechnik, Steinmetzmeister, Rauchfangkehrer, Gebäudereinigung, Überlassung von
Arbeitskräften, Bewachungsgewerbe, Güterbeförderung. `GET /api/v1/trades` returns it (id, German name,
English label). Adding a trade is one line in that file.

**Input.** Optional, when starting a check: `required_trades` (list of ids) in the body of
`POST /api/v1/partners/{id}/runs` and of the Check API `POST /api/v1/checks`. It is stored on the run
(`check_runs.required_trades`), so the history and "Check again" keep it. An unknown id gives
`422 unknown_trade`.

**Comparison.** When the run is read, each required trade is compared with the GISA result of the same run:

| GISA result | Licence of this trade | Shown as |
|---|---|---|
| OK, FINDING or REVIEW (GISA answered) | at least one active, without a restriction | **Held** |
| | active, but only restricted ones ("eingeschränkt auf ...") | **Unknown**: please check whether it covers the job |
| | only ended or suspended ones, or none at all | **Missing** |
| | one whose state GISA does not make clear | **Unknown** |
| ERROR | – | **Unknown**: GISA could not be checked |
| NOT_APPLICABLE (no FN) | – | **Unknown**: GISA needs the company register number |
| GISA not in the run (no key) | – | **Unknown**: GISA is not set up |

"Missing" needs a real answer from GISA. When GISA could not tell, the result is "Unknown", never "Missing"
(the same rule as everywhere: a wrong red is worse than "could not check").

**Matching** is on the wording of the licence (GISA `Wortlaut`), whole words from the start, case-insensitive:
"Baumeister eingeschränkt auf Erdbau" is a Baumeister licence, "Holzbau-Meister" is not. A licence whose
wording says "eingeschränkt" or "beschränkt" covers only part of the trade, so it gives "Unknown" with the full
wording, and the user decides whether it covers the job ("Gesellschaft mit beschränkter Haftung" in a name is
not a restriction). An unrestricted active licence of the same trade still gives "Held". The trade keys
(`GewerbeSchluessel`) would be exact, but we have no verified list of them yet; once we have (the code table
is open data on data.gv.at), match on the key instead.

**Overall result.** A missing licence does **not** change the traffic light: that stays the result of the
sources ([overall-result.md](overall-result.md)). The required licences are shown in their own box right
under it, red when one is missing (decided with the team).

## Where it is shown

- **New Check** (`/checks/new`): checkboxes "Required licences (optional)".
- **Check result** (`/checks/{id}`): the box "Required licences" with held / missing / unknown, the
  explanation and the matching GISA licences. "Check again" keeps the same trades.
- **API**: `required_trades` and `required_licences` on every run (`GET /api/v1/runs/{id}`, Check API).
- **Evidence record and PDF report**: `required_trades` is part of the run data (only when chosen, so older
  records stay valid), `required_licences` stores what the screen showed. The PDF lists them under
  "Required licences" / "Erforderliche Gewerbeberechtigungen".

## To verify with real GISA answers

1. The exact wording of the licences in our catalogue (e.g. "Gas- und Sanitärtechnik" vs. the older
   "Installateur"); add patterns where needed.
2. How restrictions are written in real licences: only "eingeschränkt auf ..." / "beschränkt auf ..." in the
   wording, or also in a separate field of `GetGewerbeV2` (then read that field too).
