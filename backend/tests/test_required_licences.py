"""Required licences: the trades a job needs, compared with GISA (S4.7, SCRUM-52).

GISA is FakeGisa (tests/conftest.py): one active "Baumeister" licence and one suspended
"Handelsgewerbe" licence, unless a test changes the answer.
"""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import CheckStatus
from app.checks.evidence import verify_evidence
from app.checks.licences import TRADES, compare
from app.db.models import CheckRun, EvidenceRecord


@pytest.fixture
def gisa_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GISA_API_KEY", "test-key")


def add_partner(client: TestClient, **fields: str) -> dict:
    response = client.post(
        "/api/v1/partners", json=fields or {"company_register_number": "FN 123456a"}
    )
    assert response.status_code == 201, response.text
    return response.json()


def start(client: TestClient, partner_id: str, trades: list[str] | None = None):
    body = None if trades is None else {"required_trades": trades}
    return client.post(f"/api/v1/partners/{partner_id}/runs", json=body)


def finished(client: TestClient, run_id: str) -> dict:
    return client.get(f"/api/v1/runs/{run_id}").json()


def by_trade(run: dict) -> dict[str, dict]:
    return {r["trade"]: r for r in run["required_licences"]}


def licence(trade: str, **fields) -> dict:
    return {
        "gisaNumber": "1",
        "trade": trade,
        "start": "2018-01-01",
        "end": None,
        "historic": False,
        "suspended": False,
        "detail": True,
        **fields,
    }


# --- catalogue -----------------------------------------------------------------------------


def test_catalogue_lists_every_trade(client: TestClient) -> None:
    response = client.get("/api/v1/trades")

    assert response.status_code == 200
    trades = response.json()
    assert [t["id"] for t in trades] == [t.id for t in TRADES]
    assert trades[0] == {
        "id": "baumeister",
        "name": "Baumeister",
        "label": "Master builder",
    }


def test_reviewer_may_read_the_catalogue(anonymous_client: TestClient, tokens) -> None:
    headers = {
        "Authorization": "Bearer "
        + tokens.make(extra={"realm_access": {"roles": ["reviewer"]}})
    }
    assert anonymous_client.get("/api/v1/trades", headers=headers).status_code == 200


@pytest.mark.parametrize(
    ("wording", "trade"),
    [
        ("Baumeister", "baumeister"),
        ("Holzbau-Meister", "holzbau"),
        ("Elektrotechnik", "elektrotechnik"),
        ("Gas- und Sanitärtechnik", "gas_sanitaer"),
        ("Platten- und Fliesenleger", "fliesen"),
        ("Überlassung von Arbeitskräften", "arbeitskraefte"),
        ("Güterbeförderung mit Kraftfahrzeugen", "gueterbefoerderung"),
    ],
)
def test_licence_wording_matches_its_trade(wording: str, trade: str) -> None:
    raw = {"stichtag": "2026-12-03", "licences": [licence(wording)]}

    (result,) = compare([trade], CheckStatus.OK.value, raw)

    assert result.state == "held"


@pytest.mark.parametrize(
    ("wording", "trade"),
    [
        ("Holzbau-Meister", "baumeister"),  # not a Baumeister licence
        ("Handelsgewerbe", "elektrotechnik"),
        ("Malerei (Kunsthandwerk)", "maler"),
    ],
)
def test_other_wording_does_not_match(wording: str, trade: str) -> None:
    raw = {"stichtag": "2026-12-03", "licences": [licence(wording)]}

    (result,) = compare([trade], CheckStatus.OK.value, raw)

    assert result.state == "missing"


def test_ended_or_suspended_licence_is_missing() -> None:
    raw = {
        "stichtag": "2026-12-03",
        "licences": [
            licence("Baumeister", end="2025-01-01"),
            licence("Elektrotechnik", suspended=True, suspendedFrom="2024-01-01"),
        ],
    }

    baumeister, elektro = compare(
        ["baumeister", "elektrotechnik"], CheckStatus.FINDING.value, raw
    )

    assert (baumeister.state, elektro.state) == ("missing", "missing")
    assert "ended or is suspended" in baumeister.explanation


def test_no_licence_at_all_is_missing() -> None:
    raw = {"stichtag": "2026-12-03", "licences": []}

    (result,) = compare(["baumeister"], CheckStatus.REVIEW.value, raw)

    assert result.state == "missing"
    assert result.explanation == "GISA lists no licence for Baumeister."


@pytest.mark.parametrize(
    ("status", "in_run", "text"),
    [
        (CheckStatus.ERROR.value, True, "GISA could not be checked"),
        (CheckStatus.NOT_APPLICABLE.value, True, "does not apply"),
        (None, False, "not set up"),
    ],
)
def test_without_a_gisa_answer_it_is_unknown(status, in_run, text) -> None:
    (result,) = compare(["baumeister"], status, None, gisa_in_run=in_run)

    assert result.state == "unknown"
    assert text in result.explanation


def test_licence_with_unclear_state_is_unknown() -> None:
    raw = {
        "stichtag": "2026-12-03",
        "licences": [licence("Baumeister", start=None, detail=False)],
    }

    (result,) = compare(["baumeister"], CheckStatus.REVIEW.value, raw)

    assert result.state == "unknown"


# --- runs ------------------------------------------------------------------------------------


@pytest.mark.usefixtures("gisa_enabled")
def test_run_compares_the_required_trades(client: TestClient, db: Session) -> None:
    partner = add_partner(client)

    response = start(client, partner["id"], ["elektrotechnik", "baumeister"])

    assert response.status_code == 202, response.text
    run = finished(client, response.json()["id"])
    # Stored and shown in catalogue order.
    assert run["required_trades"] == ["baumeister", "elektrotechnik"]
    result = by_trade(run)
    assert result["baumeister"]["state"] == "held"
    assert result["baumeister"]["licences"] == [
        {
            "gisa_number": "12345678",
            "trade": "Baumeister (fake GISA)",
            "state": "active",
        }
    ]
    assert result["elektrotechnik"]["state"] == "missing"
    stored = db.scalar(select(CheckRun).where(CheckRun.partner_id == partner["id"]))
    assert stored.required_trades == ["baumeister", "elektrotechnik"]


@pytest.mark.usefixtures("gisa_enabled")
def test_run_without_trades_has_no_comparison(client: TestClient, db: Session) -> None:
    partner = add_partner(client)

    run = finished(client, start(client, partner["id"]).json()["id"])

    assert run["required_trades"] == []
    assert run["required_licences"] == []
    assert db.scalar(select(CheckRun)).required_trades is None


def test_unknown_trade_is_422(client: TestClient) -> None:
    partner = add_partner(client)

    response = start(client, partner["id"], ["baumeister", "astronaut"])

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unknown_trade"
    assert "astronaut" in response.json()["detail"]["message"]


def test_without_gisa_in_the_run_the_trades_are_unknown(client: TestClient) -> None:
    partner = add_partner(client)

    run = finished(client, start(client, partner["id"], ["baumeister"]).json()["id"])

    assert "GISA" not in run["sources"]
    assert by_trade(run)["baumeister"]["state"] == "unknown"


@pytest.mark.usefixtures("gisa_enabled")
def test_partner_without_register_number_gives_unknown(client: TestClient) -> None:
    partner = add_partner(client, vat_number="ATU12345678")

    run = finished(client, start(client, partner["id"], ["baumeister"]).json()["id"])

    assert by_trade(run)["baumeister"]["state"] == "unknown"


@pytest.mark.usefixtures("gisa_enabled")
def test_check_api_takes_required_trades(client: TestClient) -> None:
    response = client.post(
        "/api/v1/checks",
        json={"company_register_number": "123456a", "required_trades": ["baumeister"]},
    )

    assert response.status_code == 202, response.text
    check = client.get(response.json()["links"]["self"]).json()
    assert check["run"]["required_licences"][0]["state"] == "held"


@pytest.mark.usefixtures("gisa_enabled")
def test_evidence_record_keeps_the_comparison_and_still_verifies(
    client: TestClient, db: Session
) -> None:
    partner = add_partner(client)
    run_id = start(client, partner["id"], ["baumeister"]).json()["id"]
    finished(client, run_id)

    record = db.scalar(select(EvidenceRecord))
    content = json.loads(record.content)

    assert content["required_trades"] == ["baumeister"]
    assert content["required_licences"][0]["state"] == "held"
    assert verify_evidence(db, record)["valid"] is True


@pytest.mark.usefixtures("gisa_enabled")
def test_evidence_record_without_trades_has_no_such_fields(
    client: TestClient, db: Session
) -> None:
    partner = add_partner(client)
    finished(client, start(client, partner["id"]).json()["id"])

    content = json.loads(db.scalar(select(EvidenceRecord)).content)

    assert "required_trades" not in content
    assert "required_licences" not in content


@pytest.mark.usefixtures("gisa_enabled")
@pytest.mark.parametrize(
    ("lang", "words"),
    [
        ("en", ["Required licences", "held:", "MISSING:"]),
        ("de", ["Erforderliche Gewerbeberechtigungen", "vorhanden:", "FEHLT:"]),
    ],
)
def test_pdf_report_lists_the_required_licences(
    client: TestClient, lang: str, words: list[str]
) -> None:
    from tests.test_report_pdf import pdf_text

    partner = add_partner(client)
    run_id = start(client, partner["id"], ["baumeister", "elektrotechnik"]).json()["id"]
    finished(client, run_id)

    response = client.get(f"/api/v1/runs/{run_id}/report.pdf", params={"lang": lang})

    assert response.status_code == 200
    text = pdf_text(response.content)
    for word in words:
        assert word in text
    assert "Elektrotechnik" in text


def test_check_api_with_unknown_trade_adds_no_partner(
    client: TestClient, db: Session
) -> None:
    from app.db.models import Partner

    response = client.post(
        "/api/v1/checks",
        json={"company_register_number": "654321b", "required_trades": ["astronaut"]},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unknown_trade"
    assert db.scalars(select(Partner)).all() == []


@pytest.mark.parametrize(
    "wording",
    [
        "Baumeister eingeschränkt auf Erdbau",
        "Elektrotechnik, beschränkt auf Schwachstromanlagen",
    ],
)
def test_restricted_licence_is_unknown_not_held(wording: str) -> None:
    trade = "baumeister" if "Baumeister" in wording else "elektrotechnik"
    raw = {"stichtag": "2026-12-03", "licences": [licence(wording)]}

    (result,) = compare([trade], CheckStatus.OK.value, raw)

    assert result.state == "unknown"
    assert "restricted" in result.explanation
    assert wording in result.explanation


def test_unrestricted_licence_wins_over_a_restricted_one() -> None:
    raw = {
        "stichtag": "2026-12-03",
        "licences": [
            licence("Baumeister eingeschränkt auf Erdbau"),
            licence("Baumeister", gisaNumber="2"),
        ],
    }

    (result,) = compare(["baumeister"], CheckStatus.OK.value, raw)

    assert result.state == "held"


def test_company_form_in_the_wording_is_not_a_restriction() -> None:
    raw = {
        "stichtag": "2026-12-03",
        "licences": [
            licence("Baumeister (Muster Gesellschaft mit beschränkter Haftung)")
        ],
    }

    (result,) = compare(["baumeister"], CheckStatus.OK.value, raw)

    assert result.state == "held"


@pytest.mark.usefixtures("gisa_enabled")
def test_same_key_with_trades_in_another_order_is_the_same_check(
    client: TestClient, db: Session
) -> None:
    headers = {"Idempotency-Key": "order-1"}
    body = {"company_register_number": "123456a"}
    first = client.post(
        "/api/v1/checks",
        json={**body, "required_trades": ["elektrotechnik", "baumeister"]},
        headers=headers,
    )
    again = client.post(
        "/api/v1/checks",
        json={
            **body,
            "required_trades": ["baumeister", "elektrotechnik", "baumeister"],
        },
        headers=headers,
    )

    assert first.status_code == 202, first.text
    assert again.status_code == 200, again.text
    assert again.json()["check_id"] == first.json()["check_id"]
    assert len(db.scalars(select(CheckRun)).all()) == 1


@pytest.mark.usefixtures("gisa_enabled")
def test_same_key_with_other_trades_is_still_409(client: TestClient) -> None:
    headers = {"Idempotency-Key": "order-2"}
    body = {"company_register_number": "123456a"}
    client.post(
        "/api/v1/checks",
        json={**body, "required_trades": ["baumeister"]},
        headers=headers,
    )

    response = client.post(
        "/api/v1/checks",
        json={**body, "required_trades": ["tischler"]},
        headers=headers,
    )

    assert response.status_code == 409
