"""Required licences: does the partner hold the trades the job needs? (S4.7, SCRUM-52)

    GET /api/v1/trades    the catalogue of trades a check can ask for

When starting a check the user can pick the trades the job needs, e.g. "Baumeister"
and "Elektrotechnik" (stored on the run as required_trades). After the run, each one
is compared with the partner's GISA licences:

    held      an active licence of this trade, without a restriction
    missing   GISA answered, and no active licence of this trade (also: only an ended
              or suspended one, or no licence at all)
    unknown   GISA could not tell: error, not asked (no FN, or GISA not set up),
              a licence of this trade whose state is unclear, or only a restricted
              one ("Baumeister eingeschränkt auf Erdbau"): the user checks whether
              the restriction covers the job

The comparison is computed when the run is read, from the stored GISA answer, so it
always matches what the GISA result shows. It does not change the overall traffic
light: that stays the result of the sources (docs/overall-result.md); a missing
licence is shown next to it.

Matching is on the wording of the licence (GISA "Wortlaut"), as in the GISA answer.
The trade keys (Gewerbeschlüssel) would be safer; see docs/required-licences.md.
"""

import re
from dataclasses import dataclass
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.adapters import gisa
from app.adapters.base import CheckStatus


@dataclass(frozen=True)
class Trade:
    id: str
    # The name of the trade in the Gewerbeordnung (shown as it is in GISA).
    name: str
    # English, for the screen next to the German name.
    label: str
    # Matches the licence wording (GISA "Wortlaut"); whole words from the start.
    pattern: re.Pattern[str]


def _trade(id_: str, name: str, label: str, pattern: str) -> Trade:
    return Trade(id_, name, label, re.compile(pattern, re.IGNORECASE))


# Regulated trades (reglementierte Gewerbe, § 94 GewO 1994) a checker typically needs
# for construction, building services and transport. A licence "eingeschränkt auf ..."
# (restricted) matches its trade, but gives "unknown", not "held" (see _RESTRICTED).
# Order: as shown on the screen.
TRADES: tuple[Trade, ...] = (
    _trade("baumeister", "Baumeister", "Master builder", r"\bbaumeister"),
    _trade("holzbau", "Holzbau-Meister", "Timber construction", r"\bholzbau-?meister|\bzimmer(?:er|meister)"),
    _trade("elektrotechnik", "Elektrotechnik", "Electrical engineering", r"\belektrotechnik"),
    _trade("gas_sanitaer", "Gas- und Sanitärtechnik", "Gas and plumbing", r"\bgas-? und sanitärtechnik|\binstallateur"),
    _trade("heizung", "Heizungstechnik", "Heating", r"\bheizungs?technik|\bzentralheizungsbau"),
    _trade("lueftung", "Lüftungstechnik", "Ventilation", r"\blüftungs(?:anlagen)?technik"),
    _trade("kaelte", "Kälte- und Klimatechnik", "Refrigeration and air conditioning", r"\bkälte(?:anlagen)?-?\s*(?:und klima)?technik|\bklimatechnik"),
    _trade("dachdecker", "Dachdecker", "Roofer", r"\bdachdecker"),
    _trade("spengler", "Spengler", "Sheet metal worker", r"\bspengler"),
    _trade("tischler", "Tischler", "Carpenter (joinery)", r"\btischler"),
    _trade("maler", "Maler und Anstreicher", "Painter", r"\bmaler\b|\banstreicher"),
    _trade("fliesen", "Platten- und Fliesenleger", "Tiler", r"\bplatten-? und fliesenleger|\bfliesenleger"),
    _trade("glaser", "Glaser", "Glazier", r"\bglaser\b"),
    _trade("metalltechnik", "Metalltechnik (Schlosser)", "Metal work", r"\bmetalltechnik|\bschlosser"),
    _trade("steinmetz", "Steinmetzmeister", "Stonemason", r"\bsteinmetz"),
    _trade("rauchfangkehrer", "Rauchfangkehrer", "Chimney sweep", r"\brauchfangkehrer"),
    _trade("gebaeudereinigung", "Denkmal-, Fassaden- und Gebäudereinigung", "Building cleaning", r"\bgebäudereinigung"),
    _trade("arbeitskraefte", "Überlassung von Arbeitskräften", "Temporary staffing", r"\büberlassung von arbeitskräften|\barbeitskräfteüberlassung"),
    _trade("bewachung", "Bewachungsgewerbe", "Security services", r"\bbewachung|\bsicherheitsgewerbe"),
    _trade("gueterbefoerderung", "Güterbeförderung mit Kraftfahrzeugen", "Goods transport by road", r"\bgüterbeförderung"),
)  # fmt: skip

TRADES_BY_ID = {trade.id: trade for trade in TRADES}

# "Baumeister eingeschränkt auf Erdbau", "... beschränkt auf ...": the licence covers
# only part of the trade, so we cannot say that the job is covered. ("beschränkter
# Haftung" does not match: whole words only.)
_RESTRICTED = re.compile(r"\b(?:eingeschränkt|beschränkt)\b", re.IGNORECASE)


def is_restricted(licence: dict[str, Any]) -> bool:
    wording = licence.get("trade")
    return isinstance(wording, str) and bool(_RESTRICTED.search(wording))


MAX_REQUIRED_TRADES = len(TRADES)


def known_trades(ids: list[str] | None) -> list[str]:
    """The ids in catalogue order, without unknown ones and duplicates."""
    wanted = set(ids or [])
    return [trade.id for trade in TRADES if trade.id in wanted]


def unknown_trades(ids: list[str] | None) -> list[str]:
    return [id_ for id_ in dict.fromkeys(ids or []) if id_ not in TRADES_BY_ID]


State = Literal["held", "missing", "unknown"]


class RequiredLicence(BaseModel):
    trade: str
    name: str
    label: str
    state: State
    # Why, in one sentence.
    explanation: str
    # The matching licences from GISA (GISA number, wording, state).
    licences: list[dict[str, Any]] = []


def _matching(trade: Trade, found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        licence
        for licence in found
        if isinstance(licence.get("trade"), str)
        and trade.pattern.search(licence["trade"])
    ]


def compare(
    required: list[str] | None,
    gisa_status: str | None,
    gisa_raw: dict[str, Any] | None,
    *,
    gisa_in_run: bool = True,
) -> list[RequiredLicence]:
    """Held / missing / unknown for each required trade (see the module docstring)."""
    ids = known_trades(required)
    if not ids:
        return []
    answered = gisa_status in (
        CheckStatus.OK.value,
        CheckStatus.FINDING.value,
        CheckStatus.REVIEW.value,
    )
    found = gisa.licences(gisa_raw) if answered and gisa_raw else []
    out: list[RequiredLicence] = []
    for id_ in ids:
        trade = TRADES_BY_ID[id_]
        base = {"trade": trade.id, "name": trade.name, "label": trade.label}
        if not answered:
            out.append(
                RequiredLicence(
                    **base,
                    state="unknown",
                    explanation=_why_unknown(gisa_status, gisa_in_run),
                )
            )
            continue
        matches = _matching(trade, found)
        shown = [
            {
                "gisa_number": m.get("gisaNumber"),
                "trade": m.get("trade"),
                "state": m.get("state"),
            }
            for m in matches
        ]
        active = [m for m in matches if m.get("state") == gisa.ACTIVE]
        states = {m.get("state") for m in matches}
        if any(not is_restricted(m) for m in active):
            state, text = "held", f"GISA lists an active licence for {trade.name}."
        elif active:
            state, text = (
                "unknown",
                f"GISA lists only a restricted licence for {trade.name} "
                f'("{active[0].get("trade")}"). Please check whether it covers the job.',
            )
        elif gisa.UNKNOWN in states:
            state, text = (
                "unknown",
                f"GISA lists a licence for {trade.name}, but its state is unclear. "
                "Please look at the licences.",
            )
        elif matches:
            state, text = (
                "missing",
                f"The licence for {trade.name} has ended or is suspended.",
            )
        else:
            state, text = "missing", f"GISA lists no licence for {trade.name}."
        out.append(
            RequiredLicence(**base, state=state, explanation=text, licences=shown)
        )
    return out


def _why_unknown(gisa_status: str | None, gisa_in_run: bool) -> str:
    if not gisa_in_run:
        return (
            "GISA is not set up on this server, so the licences could not be checked."
        )
    if gisa_status == CheckStatus.NOT_APPLICABLE.value:
        return (
            "GISA does not apply to this partner: it covers Austrian companies with a "
            "company register number."
        )
    if gisa_status == CheckStatus.ERROR.value:
        return (
            "GISA could not be checked, so it is not known whether the licence is held."
        )
    return "Waiting for GISA."


def compare_run(run: Any, results: list[Any]) -> list[RequiredLicence]:
    """compare() for a run and its stored results (CheckRun, CheckResult rows)."""
    required = getattr(run, "required_trades", None)
    if not required:
        return []
    result = next((r for r in results if r.source == gisa.SOURCE), None)
    in_run = gisa.SOURCE in (run.sources or [])
    if result is None and in_run and run.status != "running":
        status: str | None = CheckStatus.ERROR.value
    else:
        status = result.status if result is not None else None
    return compare(
        required,
        status,
        result.raw_response if result is not None else None,
        gisa_in_run=in_run,
    )


# --- API ---------------------------------------------------------------------------------
router = APIRouter(prefix="/trades", tags=["check runs"])


class TradeOut(BaseModel):
    id: str
    name: str
    label: str


@router.get("", response_model=list[TradeOut])
def list_trades() -> list[TradeOut]:
    """The trades a check can require, in the order the screen shows them."""
    return [TradeOut(id=t.id, name=t.name, label=t.label) for t in TRADES]
