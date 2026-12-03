"""Find a company in the Firmenbuch by its name (S3.3, SCRUM-59).

    GET /api/v1/register-search?name=Muster Bau   matches with FN, seat and legal form

A checker who knows only the name of a partner searches the company register and
picks the right company; the chosen match fills the company register number (FN) and
the name. Several companies have similar names, so a match is never picked
automatically: with more than one match the answer is marked "unclear" until the user
chooses one, and even a single match needs a click.

We ask the same JustizOnline "FBW-WebServices (HVD)" as the Firmenbuch check
(app/adapters/firmenbuch.py), with the company search instead of an extract:

    <suche:SUCHEFIRMAREQUEST>
      <suche:FIRMENWORTLAUT>Muster Bau</suche:FIRMENWORTLAUT>
      <suche:EXAKTESUCHE>false</suche:EXAKTESUCHE>    false: also similar spellings
      <suche:SUCHBEREICH>1</suche:SUCHBEREICH>        1: registered and deleted companies
      <suche:GERICHT/> <suche:RECHTSFORM/> <suche:RECHTSEIGENSCHAFT/> <suche:ORTNR/>
    </suche:SUCHEFIRMAREQUEST>

Every hit (<ERGEBNIS>) has FNR, STATUS (empty for a current company), NAME, SITZ,
RECHTSFORM (CODE, TEXT) and GERICHT (CODE, TEXT). UNVERIFIED: the request and answer
follow a description of the interface, not a real call; see docs/register-search.md
for what to check once a search works with the real key.

FIRMENBUCH_ADAPTER=fake-... answers from a small fake list without network, like the
Firmenbuch check. Nothing of the search is stored: it only fills a form.
"""

import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Annotated, Any, Literal
from xml.sax.saxutils import escape

import httpx2 as httpx
from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel

from app.adapters import firmenbuch
from app.adapters.base import BAD_RESPONSE, NO_ANSWER_IN_TIME, NOT_REACHABLE, Scenario
from app.adapters.fake import adapter_setting
from app.adapters.limits import Limits
from app.errors import api_error
from app.partners.register import normalize_register_number

SEARCH_NAMESPACE = "ns://firmenbuch.justiz.gv.at/Abfrage/SucheFirmaRequest"
# 1: registered and deleted companies, without branches (a deleted company is shown,
# marked as deleted, so the user does not pick it by mistake).
SEARCH_SCOPE = "1"
MIN_NAME_LENGTH = 3
MAX_NAME_LENGTH = 100
# More hits are not shown: the user should type a more precise name.
MAX_MATCHES = 25

# A star is the register's wildcard; we add none and do not pass one on, so a short
# name cannot turn into a search over half the register.
_WILDCARDS = re.compile(r"[*?%]")

Status = Literal["active", "deleted", "historical"]


@dataclass(frozen=True)
class Match:
    register_number: str
    name: str
    seat: str | None
    legal_form: str | None
    court: str | None
    status: Status


@dataclass
class SearchAnswer:
    matches: list[Match] = field(default_factory=list)
    # True when the register had more hits than MAX_MATCHES.
    truncated: bool = False
    error: str | None = None
    message: str | None = None


def clean_name(name: str) -> str:
    """The name as we send it: no wildcards, single spaces."""
    return " ".join(_WILDCARDS.sub(" ", name).split())


def build_search_request(name: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<soap:Envelope xmlns:soap="{firmenbuch.SOAP12_NAMESPACE}" '
        f'xmlns:suche="{SEARCH_NAMESPACE}">'
        "<soap:Header/><soap:Body><suche:SUCHEFIRMAREQUEST>"
        f"<suche:FIRMENWORTLAUT>{escape(name)}</suche:FIRMENWORTLAUT>"
        "<suche:EXAKTESUCHE>false</suche:EXAKTESUCHE>"
        f"<suche:SUCHBEREICH>{SEARCH_SCOPE}</suche:SUCHBEREICH>"
        "<suche:GERICHT/><suche:RECHTSFORM/><suche:RECHTSEIGENSCHAFT/><suche:ORTNR/>"
        "</suche:SUCHEFIRMAREQUEST></soap:Body></soap:Envelope>"
    )


def _name(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _child(element: ET.Element, name: str) -> ET.Element | None:
    return next((child for child in element if _name(child) == name), None)


def _text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    return " ".join("".join(element.itertext()).split()) or None


def _status(text: str | None) -> Status:
    """STATUS is empty for a current company; otherwise it says why it is not."""
    if not text:
        return "active"
    if re.search(r"gelöscht|löschung|deleted", text, re.IGNORECASE):
        return "deleted"
    return "historical"


def match_from(element: ET.Element) -> Match | None:
    number = _text(_child(element, "FNR"))
    # A company can have several name lines.
    names = [
        _text(child) for child in element if _name(child) == "NAME" and _text(child)
    ]
    if not number or not names:
        return None
    legal_form = _child(element, "RECHTSFORM")
    court = _child(element, "GERICHT")
    return Match(
        # The register writes "58468 h"; we store "58468h" (app/partners/register.py).
        register_number=normalize_register_number(number),
        name=" ".join(n for n in names if n),
        seat=_text(_child(element, "SITZ")),
        legal_form=_text(_child(legal_form, "TEXT"))
        if legal_form is not None
        else None,
        court=_text(_child(court, "TEXT")) if court is not None else None,
        status=_status(_text(_child(element, "STATUS"))),
    )


def parse_search_response(body: str) -> SearchAnswer:
    """The hits of a SUCHEFIRMARESPONSE; an error for a fault or an answer we do not know.

    Parsed with defusedxml (no entities, no DTD), as it comes from outside. Raises
    ET.ParseError if the body is not XML.
    """
    root = SafeET.fromstring(body)
    for element in root.iter():
        if _name(element) == "Fault":
            reason = next(
                (
                    _text(e)
                    for e in element.iter()
                    if _name(e) in ("Text", "faultstring") and _text(e)
                ),
                None,
            )
            return SearchAnswer(error=firmenbuch.SOAP_FAULT, message=reason)
    answer = next((e for e in root.iter() if _name(e) == "SUCHEFIRMARESPONSE"), None)
    if answer is None:
        return SearchAnswer(error=BAD_RESPONSE, message="no SUCHEFIRMARESPONSE")
    matches = [
        found
        for found in (match_from(e) for e in answer if _name(e) == "ERGEBNIS")
        if found is not None
    ]
    # Current companies first; the register's order within each group stays.
    matches.sort(key=lambda m: m.status != "active")
    return SearchAnswer(
        matches=matches[:MAX_MATCHES], truncated=len(matches) > MAX_MATCHES
    )


# --- fake answers (FIRMENBUCH_ADAPTER=fake-...) ------------------------------------------
FAKE_COMPANIES = [
    Match("345678k", "Muster Bau GmbH", "St. Pölten", "Gesellschaft mit beschränkter Haftung", "Landesgericht St. Pölten", "active"),
    Match("412233b", "Muster Bau Holding GmbH", "Wien", "Gesellschaft mit beschränkter Haftung", "Handelsgericht Wien", "active"),
    Match("298871d", "Muster Bau KG", "Linz", "Kommanditgesellschaft", "Landesgericht Linz", "active"),
    Match("187654p", "Muster Bau GmbH in Liqu.", "Graz", "Gesellschaft mit beschränkter Haftung", "Landesgericht für ZRS Graz", "deleted"),
    Match("287654w", "Bergblick Hotel GmbH", "Innsbruck", "Gesellschaft mit beschränkter Haftung", "Landesgericht Innsbruck", "active"),
    Match("398765p", "Wiener Elektro KG", "Wien", "Kommanditgesellschaft", "Handelsgericht Wien", "active"),
    Match("512345s", "Donau Spedition GmbH", "Krems an der Donau", "Gesellschaft mit beschränkter Haftung", "Landesgericht Krems an der Donau", "active"),
]  # fmt: skip


def fake_search(name: str, scenario: Scenario) -> SearchAnswer:
    if scenario == Scenario.TIMEOUT:
        return SearchAnswer(error=NO_ANSWER_IN_TIME)
    if scenario == Scenario.MALFORMED:
        return SearchAnswer(error=BAD_RESPONSE, message="fake malformed answer")
    words = name.casefold().split()
    found = [
        m for m in FAKE_COMPANIES if all(word in m.name.casefold() for word in words)
    ]
    found.sort(key=lambda m: m.status != "active")
    return SearchAnswer(matches=found)


class RegisterSearch:
    """Searches the Firmenbuch by name; one instance per request."""

    def __init__(
        self,
        base_url: str = firmenbuch.DEFAULT_BASE_URL,
        api_key: str | None = None,
        *,
        scenario: Scenario | None = None,
        timeout: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url
        self._api_key = (api_key or "").strip() or None
        self.scenario = scenario
        self._timeout = (
            timeout
            if timeout is not None
            else Limits.from_env(firmenbuch.SOURCE).timeout
        )
        # Tests pass a fake transport, so they never need the internet.
        self._transport = transport

    @property
    def available(self) -> bool:
        return self.scenario is not None or self._api_key is not None

    @property
    def fake(self) -> bool:
        return self.scenario is not None

    def search(self, name: str) -> SearchAnswer:
        if self.scenario is not None:
            return fake_search(name, self.scenario)
        if self._api_key is None:
            return SearchAnswer(error=firmenbuch.NO_API_KEY)
        try:
            with httpx.Client(transport=self._transport) as client:
                response = client.post(
                    self.base_url,
                    content=build_search_request(name).encode("utf-8"),
                    headers={
                        "Content-Type": "application/soap+xml;charset=UTF-8",
                        firmenbuch.API_KEY_HEADER: self._api_key,
                    },
                    timeout=self._timeout,
                )
        except httpx.TimeoutException:
            return SearchAnswer(error=NO_ANSWER_IN_TIME)
        except httpx.HTTPError:
            return SearchAnswer(error=NOT_REACHABLE)
        try:
            answer = parse_search_response(response.text)
        except (ET.ParseError, DefusedXmlException):
            answer = SearchAnswer(error=BAD_RESPONSE, message=response.text[:300])
        if answer.error is None and response.status_code >= 400:
            answer = SearchAnswer(
                error=BAD_RESPONSE, message=f"HTTP {response.status_code}"
            )
        return answer


def get_register_search() -> RegisterSearch:
    """FastAPI dependency; same settings as the Firmenbuch check (docs/firmenbuch.md)."""
    return RegisterSearch(
        os.environ.get("FIRMENBUCH_BASE_URL") or firmenbuch.DEFAULT_BASE_URL,
        os.environ.get("FIRMENBUCH_API_KEY"),
        scenario=adapter_setting(firmenbuch.SOURCE),
    )


# --- API ---------------------------------------------------------------------------------
router = APIRouter(prefix="/register-search", tags=["partners"])


class MatchOut(BaseModel):
    register_number: str
    name: str
    seat: str | None
    legal_form: str | None
    court: str | None
    # active, or deleted / historical: shown, but marked, so nobody picks it by mistake.
    status: Status


class SearchOut(BaseModel):
    name: str
    matches: list[MatchOut]
    # More than one current company matches: the user has to choose (never automatic).
    unclear: bool
    truncated: bool
    # Fake answers (FIRMENBUCH_ADAPTER=fake-...), not from the register.
    fake: bool


_ERROR_MESSAGES = {
    NO_ANSWER_IN_TIME: "The company register did not answer in time. Please try again.",
    NOT_REACHABLE: "The company register could not be reached. Please try again.",
}


@router.get(
    "",
    response_model=SearchOut,
    responses={
        422: {"description": "Name too short"},
        503: {"description": "Search not set up or the register did not answer"},
    },
)
def search_register(
    searcher: Annotated[RegisterSearch, Depends(get_register_search)],
    name: str = Query(max_length=MAX_NAME_LENGTH, description="Name or part of it."),
) -> dict[str, Any]:
    """Companies in the Firmenbuch whose name matches; nothing is stored."""
    cleaned = clean_name(name)
    if len(cleaned) < MIN_NAME_LENGTH:
        raise api_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "name_too_short",
            f"Please enter at least {MIN_NAME_LENGTH} characters of the name.",
            field="name",
        )
    if not searcher.available:
        raise api_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "register_search_not_set_up",
            "The search in the company register is not set up on this server yet. "
            "Please enter the company register number yourself.",
        )
    answer = searcher.search(cleaned)
    if answer.error is not None:
        raise api_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "register_search_failed",
            _ERROR_MESSAGES.get(
                answer.error,
                "The company register could not answer this search. Please try "
                "again or enter the company register number yourself.",
            ),
        )
    active = [m for m in answer.matches if m.status == "active"]
    return {
        "name": cleaned,
        "matches": [MatchOut(**m.__dict__) for m in answer.matches],
        "unclear": len(active) > 1,
        "truncated": answer.truncated,
        "fake": searcher.fake,
    }
