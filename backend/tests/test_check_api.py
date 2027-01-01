"""Check API for ERP software (SCRUM-54, S7.2). See docs/check-api.md."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import ApiToken, ApiTokenUsage, CheckRun, Partner
from app.tenancy import TEST_ORGANIZATION_ID
from tests.test_api_tokens import api_token_header

VAT = "ATU12345678"


def check(client: TestClient, key: str | None = None, **body):
    headers = {"Idempotency-Key": key} if key else {}
    return client.post("/api/v1/checks", json=body, headers=headers)


def partners(db: Session) -> list[Partner]:
    return list(db.scalars(select(Partner)))


def runs(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(CheckRun)) or 0


# --- Start a check -------------------------------------------------------------


def test_new_partner_is_created_and_checked(client: TestClient, db: Session) -> None:
    response = check(client, vat_number="atu 1234 5678", company_name=" ACME GmbH ")

    assert response.status_code == 202, response.text
    body = response.json()
    assert body["partner_created"] is True
    assert body["status"] == "running"
    assert body["run"]["sources"] == ["VIES", "BMF", "HFU"]
    [partner] = partners(db)
    assert partner.vat_number == VAT
    assert partner.company_name == "ACME GmbH"
    assert body["partner_id"] == str(partner.id)
    assert body["links"] == {
        "self": f"/api/v1/checks/{body['check_id']}",
        "partner": f"/api/v1/partners/{partner.id}",
        "history": f"/api/v1/history?partner_id={partner.id}",
        "report_pdf": f"/api/v1/runs/{body['check_id']}/report.pdf",
    }


def test_known_partner_is_found_by_vat_number(client: TestClient, db: Session) -> None:
    known = client.post("/api/v1/partners", json={"vat_number": VAT}).json()

    body = check(client, vat_number=VAT).json()

    assert body["partner_id"] == known["id"]
    assert body["partner_created"] is False
    assert len(partners(db)) == 1


def test_known_partner_is_found_by_register_number(
    client: TestClient, db: Session
) -> None:
    known = client.post(
        "/api/v1/partners", json={"company_register_number": "FN 123456a"}
    ).json()

    body = check(client, company_register_number="fn 123.456 A").json()

    assert body["partner_id"] == known["id"]
    assert body["partner_created"] is False


def test_known_partner_by_id(client: TestClient) -> None:
    known = client.post("/api/v1/partners", json={"vat_number": VAT}).json()

    response = check(client, partner_id=known["id"])

    assert response.status_code == 202
    assert response.json()["partner_id"] == known["id"]


def test_unknown_partner_id_is_404(client: TestClient) -> None:
    response = check(client, partner_id=str(uuid.uuid4()))

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "partner_not_found"


def test_partner_id_and_numbers_together_are_refused(client: TestClient) -> None:
    response = check(client, partner_id=str(uuid.uuid4()), vat_number=VAT)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "ambiguous_partner"


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({}, "missing_identifier"),
        ({"vat_number": "DE123"}, None),
        ({"company_register_number": "123"}, "invalid_register_number_format"),
    ],
)
def test_invalid_numbers_are_422(
    client: TestClient, db: Session, body: dict, code: str | None
) -> None:
    response = check(client, **body)

    assert response.status_code == 422, response.text
    if code:
        assert response.json()["detail"]["code"] == code
    assert partners(db) == []


def test_numbers_of_two_different_partners_are_refused(
    client: TestClient, db: Session
) -> None:
    client.post("/api/v1/partners", json={"vat_number": VAT})
    client.post("/api/v1/partners", json={"company_register_number": "FN 123456a"})

    response = check(client, vat_number=VAT, company_register_number="FN 123456a")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "partner_mismatch"
    assert runs(db) == 0


def test_numbers_that_contradict_the_stored_partner_are_refused(
    client: TestClient,
) -> None:
    client.post(
        "/api/v1/partners",
        json={"vat_number": VAT, "company_register_number": "FN 123456a"},
    )

    response = check(client, vat_number=VAT, company_register_number="FN 654321b")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "partner_mismatch"


@pytest.mark.parametrize(
    ("stored", "missing"),
    [
        ({"vat_number": VAT}, "company_register_number"),
        ({"company_register_number": "FN 123456a"}, "vat_number"),
    ],
)
def test_number_the_stored_partner_lacks_is_refused(
    client: TestClient, db: Session, stored: dict[str, str], missing: str
) -> None:
    # SCRUM-248: the number was ignored, its sources were left out and the result
    # could still be green.
    client.post("/api/v1/partners", json=stored)

    response = check(client, vat_number=VAT, company_register_number="FN 123456a")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "partner_mismatch"
    assert response.json()["detail"]["field"] == missing
    assert runs(db) == 0


def test_archived_partner_is_409(client: TestClient) -> None:
    known = client.post("/api/v1/partners", json={"vat_number": VAT}).json()
    client.patch(f"/api/v1/partners/{known['id']}/archive")

    response = check(client, vat_number=VAT)

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "partner_archived"


# --- Read a check --------------------------------------------------------------


def test_get_returns_the_finished_check(client: TestClient) -> None:
    started = check(client, vat_number=VAT).json()

    response = client.get(started["links"]["self"])

    assert response.status_code == 200
    body = response.json()
    assert body["check_id"] == started["check_id"]
    assert body["status"] in ("complete", "incomplete")
    assert {r["source"] for r in body["run"]["results"]} >= {"VIES", "BMF", "HFU"}
    assert body["run"]["overall"] is not None


def test_get_unknown_check_is_404(client: TestClient) -> None:
    response = client.get(f"/api/v1/checks/{uuid.uuid4()}")

    assert response.status_code == 404


def test_report_link_gives_the_pdf(client: TestClient) -> None:
    started = check(client, vat_number=VAT).json()

    response = client.get(started["links"]["report_pdf"])

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"


def test_history_link_lists_the_check(client: TestClient) -> None:
    started = check(client, vat_number=VAT).json()

    response = client.get(started["links"]["history"])

    assert response.status_code == 200
    ids = [item["id"] for item in response.json()["items"]]
    assert started["check_id"] in ids


# --- Idempotency-Key -----------------------------------------------------------


def test_same_key_gives_the_same_check(client: TestClient, db: Session) -> None:
    first = check(client, "erp-order-1", vat_number=VAT)
    again = check(client, "erp-order-1", vat_number=VAT)

    assert first.status_code == 202
    assert again.status_code == 200
    assert again.json()["check_id"] == first.json()["check_id"]
    assert runs(db) == 1


def test_without_key_every_request_is_a_new_check(
    client: TestClient, db: Session
) -> None:
    first = check(client, vat_number=VAT).json()
    second = check(client, vat_number=VAT).json()

    assert first["check_id"] != second["check_id"]
    assert runs(db) == 2


def test_same_key_with_another_request_is_409(client: TestClient, db: Session) -> None:
    check(client, "erp-order-1", vat_number=VAT)

    response = check(client, "erp-order-1", vat_number="ATU87654321")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "idempotency_key_reused"
    assert runs(db) == 1


def test_keys_of_other_organisations_do_not_mix(
    client: TestClient, tokens, db: Session
) -> None:
    from app.db.models import Organization

    other = Organization(id=uuid.uuid4(), name="Other GmbH")
    db.add(other)
    db.commit()
    check(client, "shared-key", vat_number=VAT)
    other_user = {
        "Authorization": "Bearer "
        + tokens.make(sub="other-1", extra={"organization_id": str(other.id)})
    }

    response = client.post(
        "/api/v1/checks",
        json={"vat_number": VAT},
        headers={**other_user, "Idempotency-Key": "shared-key"},
    )

    assert response.status_code == 202, response.text
    assert runs(db) == 2


def test_failed_request_does_not_use_up_the_key(client: TestClient) -> None:
    assert check(client, "k", vat_number="nonsense").status_code == 422

    assert check(client, "k", vat_number=VAT).status_code == 202


# --- Roles and API tokens ------------------------------------------------------


def make_token(db: Session, scope: str = "checker") -> ApiToken:
    token = ApiToken(
        id=uuid.uuid4(),
        organization_id=TEST_ORGANIZATION_ID,
        name="SAP",
        scope=scope,
        client_id=f"api-token-{uuid.uuid4()}",
        keycloak_client_uuid="kc-1",
        created_by_id="admin-1",
        created_by_name="Anna Admin",
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    db.add(token)
    db.commit()
    return token


def test_reviewer_may_read_but_not_start(
    anonymous_client: TestClient, client: TestClient, tokens
) -> None:
    started = check(client, vat_number=VAT).json()
    reviewer = {
        "Authorization": "Bearer "
        + tokens.make(extra={"realm_access": {"roles": ["reviewer"]}})
    }

    assert (
        anonymous_client.post(
            "/api/v1/checks", json={"vat_number": VAT}, headers=reviewer
        ).status_code
        == 403
    )
    assert (
        anonymous_client.get(started["links"]["self"], headers=reviewer).status_code
        == 200
    )


def test_checker_api_token_starts_a_check_named_after_the_token(
    anonymous_client: TestClient, tokens, db: Session
) -> None:
    token = make_token(db)
    headers = api_token_header(tokens, str(token.id))

    response = anonymous_client.post(
        "/api/v1/checks", json={"vat_number": VAT}, headers=headers
    )

    assert response.status_code == 202, response.text
    assert response.json()["run"]["started_by_name"] == "API token: SAP"


def test_reviewer_api_token_cannot_start_checks(
    anonymous_client: TestClient, tokens, db: Session
) -> None:
    token = make_token(db, scope="reviewer")
    headers = api_token_header(tokens, str(token.id), role="reviewer")

    response = anonymous_client.post(
        "/api/v1/checks", json={"vat_number": VAT}, headers=headers
    )

    assert response.status_code == 403


def test_without_sign_in_is_401(anonymous_client: TestClient) -> None:
    assert check(anonymous_client, vat_number=VAT).status_code == 401


# --- Request limit per API token -----------------------------------------------


def test_api_token_over_the_limit_gets_429(
    anonymous_client: TestClient, tokens, db: Session, monkeypatch
) -> None:
    monkeypatch.setenv("API_TOKEN_RATE_LIMIT", "3")
    token = make_token(db)
    headers = api_token_header(tokens, str(token.id))

    codes = [
        anonymous_client.get("/api/v1/partners", headers=headers).status_code
        for _ in range(4)
    ]

    assert codes[:3] == [200, 200, 200]
    assert codes[3] == 429
    response = anonymous_client.get("/api/v1/partners", headers=headers)
    assert response.json()["detail"]["code"] == "rate_limited"
    assert 1 <= int(response.headers["Retry-After"]) <= 60


def test_limit_counts_each_token_on_its_own(
    anonymous_client: TestClient, tokens, db: Session, monkeypatch
) -> None:
    monkeypatch.setenv("API_TOKEN_RATE_LIMIT", "1")
    first, second = make_token(db), make_token(db)

    a = api_token_header(tokens, str(first.id))
    b = api_token_header(tokens, str(second.id))

    assert anonymous_client.get("/api/v1/partners", headers=a).status_code == 200
    assert anonymous_client.get("/api/v1/partners", headers=b).status_code == 200
    assert anonymous_client.get("/api/v1/partners", headers=a).status_code == 429


def test_old_minutes_are_forgotten(
    anonymous_client: TestClient, tokens, db: Session, monkeypatch
) -> None:
    monkeypatch.setenv("API_TOKEN_RATE_LIMIT", "1")
    token = make_token(db)
    db.add(
        ApiTokenUsage(
            token_id=token.id,
            window_start=datetime.now(UTC).replace(second=0, microsecond=0)
            - timedelta(minutes=5),
            count=99,
        )
    )
    db.commit()

    response = anonymous_client.get(
        "/api/v1/partners", headers=api_token_header(tokens, str(token.id))
    )

    assert response.status_code == 200
    windows = db.scalars(
        select(ApiTokenUsage.window_start).where(ApiTokenUsage.token_id == token.id)
    ).all()
    assert len(windows) == 1


def test_limit_of_zero_switches_it_off(
    anonymous_client: TestClient, tokens, db: Session, monkeypatch
) -> None:
    monkeypatch.setenv("API_TOKEN_RATE_LIMIT", "0")
    token = make_token(db)
    headers = api_token_header(tokens, str(token.id))

    codes = {
        anonymous_client.get("/api/v1/partners", headers=headers).status_code
        for _ in range(5)
    }

    assert codes == {200}


def test_signed_in_users_are_not_limited(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("API_TOKEN_RATE_LIMIT", "1")

    codes = {client.get("/api/v1/partners").status_code for _ in range(3)}

    assert codes == {200}
