"""Search the Firmenbuch by company name (S3.3, SCRUM-59).

The real search is tested with a fake HTTP transport (no internet); the API with the
fake answers of FIRMENBUCH_ADAPTER=fake-ok or with a searcher chosen by the test.
"""

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient

from app.adapters.base import Scenario
from app.main import app
from app.partners.name_search import (
    MAX_MATCHES,
    RegisterSearch,
    build_search_request,
    clean_name,
    get_register_search,
    parse_search_response,
)

NS = "ns://firmenbuch.justiz.gv.at/Abfrage/SucheFirmaResponse"


def hit(fnr: str, name: str, status: str = "", seat: str = "Wien") -> str:
    return (
        f"<fb:ERGEBNIS><fb:FNR>{fnr}</fb:FNR><fb:STATUS>{status}</fb:STATUS>"
        f"<fb:NAME>{name}</fb:NAME><fb:SITZ>{seat}</fb:SITZ>"
        "<fb:RECHTSFORM><fb:CODE>GES</fb:CODE>"
        "<fb:TEXT>Gesellschaft mit beschränkter Haftung</fb:TEXT></fb:RECHTSFORM>"
        "<fb:RECHTSEIGENSCHAFT/>"
        "<fb:GERICHT><fb:CODE>007</fb:CODE><fb:TEXT>Handelsgericht Wien</fb:TEXT>"
        "</fb:GERICHT></fb:ERGEBNIS>"
    )


def answer(*hits: str) -> str:
    return (
        '<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope">'
        f'<soap:Body><fb:SUCHEFIRMARESPONSE xmlns:fb="{NS}">{"".join(hits)}'
        "</fb:SUCHEFIRMARESPONSE></soap:Body></soap:Envelope>"
    )


FAULT = (
    '<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"><soap:Body>'
    "<soap:Fault><soap:Reason><soap:Text>Unbekannter Fehler</soap:Text></soap:Reason>"
    "</soap:Fault></soap:Body></soap:Envelope>"
)


def searcher(handler, api_key: str | None = "test-key") -> RegisterSearch:
    return RegisterSearch(
        "https://fb.test/ws", api_key, transport=httpx.MockTransport(handler), timeout=1
    )


# --- request and answer --------------------------------------------------------------------


def test_request_has_the_name_and_no_wildcards() -> None:
    body = build_search_request(clean_name("  Muster*  Bau & Söhne "))

    assert "<suche:FIRMENWORTLAUT>Muster Bau &amp; Söhne</suche:FIRMENWORTLAUT>" in body
    assert "<suche:EXAKTESUCHE>false</suche:EXAKTESUCHE>" in body
    assert "<suche:SUCHBEREICH>1</suche:SUCHBEREICH>" in body
    assert "*" not in body


def test_hits_are_read_with_number_seat_and_legal_form() -> None:
    parsed = parse_search_response(answer(hit("58468 h", "Muster Bau GmbH")))

    (match,) = parsed.matches
    assert match.register_number == "58468h"
    assert match.name == "Muster Bau GmbH"
    assert match.seat == "Wien"
    assert match.legal_form == "Gesellschaft mit beschränkter Haftung"
    assert match.court == "Handelsgericht Wien"
    assert match.status == "active"


def test_deleted_companies_come_last_and_are_marked() -> None:
    parsed = parse_search_response(
        answer(
            hit("111111a", "Muster Alt GmbH", status="gelöscht"),
            hit("222222b", "Muster Neu GmbH"),
        )
    )

    assert [(m.name, m.status) for m in parsed.matches] == [
        ("Muster Neu GmbH", "active"),
        ("Muster Alt GmbH", "deleted"),
    ]


def test_too_many_hits_are_cut() -> None:
    hits = [hit(f"{100000 + i}a", f"Muster {i} GmbH") for i in range(MAX_MATCHES + 5)]

    parsed = parse_search_response(answer(*hits))

    assert len(parsed.matches) == MAX_MATCHES
    assert parsed.truncated is True


def test_no_hits_is_an_empty_list() -> None:
    parsed = parse_search_response(answer())

    assert parsed.matches == []
    assert parsed.error is None


def test_fault_and_unknown_answer_are_errors() -> None:
    assert parse_search_response(FAULT).error == "SOAP_FAULT"
    assert parse_search_response("<x/>").error is not None


def test_search_sends_the_key_in_the_header() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["key"] = request.headers.get("X-API-KEY")
        seen["body"] = request.content.decode()
        return httpx.Response(200, text=answer(hit("123456a", "Muster Bau GmbH")))

    result = searcher(handler).search("Muster Bau")

    assert seen["key"] == "test-key"
    assert "SUCHEFIRMAREQUEST" in seen["body"]
    assert [m.register_number for m in result.matches] == ["123456a"]


def test_html_error_page_is_an_error() -> None:
    result = searcher(
        lambda _r: httpx.Response(429, text="<html>Too many</html>")
    ).search("Muster")

    assert result.error is not None


def test_timeout_is_an_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    assert searcher(handler).search("Muster").error == "NO_ANSWER_IN_TIME"


def test_without_key_nothing_is_sent() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("must not be called")

    assert searcher(handler, api_key=None).available is False


# --- API -------------------------------------------------------------------------------------


@pytest.fixture
def fake_register(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FIRMENBUCH_ADAPTER", "fake-ok")


@pytest.mark.usefixtures("fake_register")
def test_several_matches_are_unclear(client: TestClient) -> None:
    response = client.get("/api/v1/register-search", params={"name": "Muster Bau"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["unclear"] is True
    assert body["fake"] is True
    names = [m["name"] for m in body["matches"]]
    assert names[0] == "Muster Bau GmbH"
    # The deleted company is shown last and marked.
    assert body["matches"][-1]["status"] == "deleted"


@pytest.mark.usefixtures("fake_register")
def test_one_match_is_not_unclear(client: TestClient) -> None:
    body = client.get("/api/v1/register-search", params={"name": "Donau"}).json()

    assert body["unclear"] is False
    assert [m["register_number"] for m in body["matches"]] == ["512345s"]


@pytest.mark.usefixtures("fake_register")
def test_short_name_is_422(client: TestClient) -> None:
    response = client.get("/api/v1/register-search", params={"name": " a* "})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "name_too_short"


def test_without_key_the_search_is_not_set_up(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("FIRMENBUCH_API_KEY", raising=False)
    monkeypatch.delenv("FIRMENBUCH_ADAPTER", raising=False)

    response = client.get("/api/v1/register-search", params={"name": "Muster"})

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "register_search_not_set_up"


@pytest.mark.parametrize("scenario", [Scenario.TIMEOUT, Scenario.MALFORMED])
def test_register_problem_is_503(client: TestClient, scenario: Scenario) -> None:
    app.dependency_overrides[get_register_search] = lambda: RegisterSearch(
        scenario=scenario
    )

    response = client.get("/api/v1/register-search", params={"name": "Muster"})

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "register_search_failed"


def test_sign_in_is_needed(anonymous_client: TestClient) -> None:
    response = anonymous_client.get(
        "/api/v1/register-search", params={"name": "Muster"}
    )

    assert response.status_code == 401
