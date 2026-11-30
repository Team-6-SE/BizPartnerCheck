"""Tamper-proof evidence records of finished check runs (S6.1)."""

import hashlib
import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.adapters.base import CheckStatus, SourceResult
from app.checks.evidence import canonical_json, verify_evidence
from app.checks.overall import DISCLAIMER
from app.checks.runs import close_stale_runs, finish_run, start_run
from app.db.models import CheckResult, CheckRun, EvidenceRecord, Organization, Partner
from app.tenancy import TEST_ORGANIZATION_ID

STARTED = datetime(2026, 11, 28, 9, 0, 0, 123456, tzinfo=UTC)
FINISHED = datetime(2026, 11, 28, 9, 0, 4, tzinfo=UTC)
SOURCES = ["VIES", "BMF", "HFU"]


def answer(source, status=CheckStatus.OK, data_as_of=None) -> SourceResult:
    raw = {"answer": source, "city": "St. Pölten"}
    return SourceResult(
        source, status, f"{source} says {status}", STARTED, data_as_of, raw
    )


def make_partner(db: Session, organization_id=None) -> Partner:
    if organization_id is None:
        organization = Organization(name="Evidence test organisation")
        db.add(organization)
        db.flush()
        organization_id = organization.id
    partner = Partner(
        organization_id=organization_id,
        vat_number="ATU33864707",
        company_register_number="123456a",
        company_name="Muster Bau GmbH",
    )
    db.add(partner)
    db.flush()
    return partner


def new_run(db: Session, partner: Partner) -> CheckRun:
    run = start_run(
        db,
        organization_id=partner.organization_id,
        partner_id=partner.id,
        sources=SOURCES,
        started_by="user-123",
        started_by_name="Anna Muster",
        started_by_email="anna@example.com",
    )
    run.started_at = STARTED
    db.commit()
    return run


def finished_run(db: Session, partner: Partner) -> CheckRun:
    run = new_run(db, partner)
    results = [
        answer("VIES"),
        answer("BMF", CheckStatus.FINDING, data_as_of=FINISHED - timedelta(hours=3)),
        answer("HFU", CheckStatus.ERROR),
    ]
    finish_run(db, run, results, now=FINISHED)
    return run


def record_of(db: Session, run: CheckRun) -> EvidenceRecord | None:
    return db.scalar(select(EvidenceRecord).where(EvidenceRecord.run_id == run.id))


def test_finished_run_is_stored_with_all_fields(db: Session) -> None:
    partner = make_partner(db)
    run = finished_run(db, partner)

    record = record_of(db, run)
    content = json.loads(record.content)

    assert content["record_id"] == str(record.id)
    assert content["recorded_at"] == "2026-11-28T09:00:04.000000Z"
    assert content["run_id"] == str(run.id)
    assert content["status"] == "incomplete"
    assert content["started_at"] == "2026-11-28T09:00:00.123456Z"
    assert content["finished_at"] == "2026-11-28T09:00:04.000000Z"
    assert content["started_by"] == {
        "type": "user",
        "id": "user-123",
        "name": "Anna Muster",
        "email": "anna@example.com",
    }
    assert content["inputs"]["vat_number"] == "ATU33864707"
    assert content["inputs"]["company_name"] == "Muster Bau GmbH"

    results = content["results"]
    assert [r["source"] for r in results] == SOURCES
    assert [r["status"] for r in results] == ["OK", "FINDING", "ERROR"]
    assert results[0]["retrieved_at"] == "2026-11-28T09:00:00.123456Z"
    assert results[0]["raw_answer"] == {"answer": "VIES", "city": "St. Pölten"}
    assert results[0]["explanation"] == "VIES says OK"
    assert results[0]["list_version"] is None
    assert results[1]["list_version"] == "2026-11-28T06:00:04.000000Z"

    assert content["overall"]["level"] == "RED"
    assert content["overall"]["disclaimer"] == DISCLAIMER


def test_hash_is_sha256_of_the_canonical_json(db: Session) -> None:
    record = record_of(db, finished_run(db, make_partner(db)))

    assert record.hash_algorithm == "sha256"
    assert record.content_hash == hashlib.sha256(record.content.encode()).hexdigest()
    assert record.content == canonical_json(json.loads(record.content))


def test_canonical_json_sorts_keys_without_spaces() -> None:
    assert (
        canonical_json({"b": 1, "a": {"y": 2, "x": "ä"}})
        == '{"a":{"x":"ä","y":2},"b":1}'
    )


def test_interrupted_run_gets_a_record_too(db: Session) -> None:
    run = new_run(db, make_partner(db))
    run.started_at = datetime.now(UTC) - timedelta(hours=1)
    db.commit()

    close_stale_runs(db)

    content = json.loads(record_of(db, run).content)
    assert [r["status"] for r in content["results"]] == ["ERROR", "ERROR", "ERROR"]


def test_running_run_has_no_record(db: Session) -> None:
    run = new_run(db, make_partner(db))

    assert record_of(db, run) is None


@pytest.mark.parametrize(
    "statement",
    ["UPDATE evidence_records SET content_hash = 'x'", "DELETE FROM evidence_records"],
)
def test_database_refuses_update_and_delete(db: Session, statement: str) -> None:
    finished_run(db, make_partner(db))

    with pytest.raises(DBAPIError, match="append-only"), db.begin_nested():
        db.execute(text(statement))


@pytest.mark.parametrize("allow_delete", ["off", "on"])
def test_database_refuses_truncate(db: Session, allow_delete: str) -> None:
    # TRUNCATE fires no row triggers; a statement trigger blocks it, even when deleting
    # is allowed.
    finished_run(db, make_partner(db))

    with pytest.raises(DBAPIError, match="append-only"), db.begin_nested():
        db.execute(
            text(f"SET LOCAL bizpartnercheck.allow_evidence_delete = '{allow_delete}'")
        )
        db.execute(text("TRUNCATE evidence_records"))


def test_delete_works_only_with_explicit_permission(db: Session) -> None:
    run = finished_run(db, make_partner(db))

    with db.begin_nested():
        db.execute(text("SET LOCAL bizpartnercheck.allow_evidence_delete = 'on'"))
        db.execute(text("DELETE FROM evidence_records"))

    assert record_of(db, run) is None


def test_unchanged_record_verifies(db: Session) -> None:
    result = verify_evidence(db, record_of(db, finished_run(db, make_partner(db))))

    assert result["valid"]
    assert result["differences"] == []


def test_changed_record_no_longer_verifies(db: Session) -> None:
    stored = record_of(db, finished_run(db, make_partner(db)))
    content = json.loads(stored.content)
    content["overall"]["level"] = "GREEN"
    # A changed copy (the database would refuse the update itself).
    changed = EvidenceRecord(
        run_id=stored.run_id,
        content=canonical_json(content),
        content_hash=stored.content_hash,
    )

    result = verify_evidence(db, changed)

    assert not result["valid"]
    assert not result["hash_valid"]


def test_changed_result_in_the_database_is_found(db: Session) -> None:
    run = finished_run(db, make_partner(db))
    db.execute(
        update(CheckResult)
        .where(CheckResult.run_id == run.id, CheckResult.source == "BMF")
        .values(status="OK")
    )

    result = verify_evidence(db, record_of(db, run))

    assert result["hash_valid"]
    assert not result["valid"]
    assert result["differences"] == ["results"]


def test_editing_the_partner_later_keeps_the_record_valid(db: Session) -> None:
    partner = make_partner(db)
    run = finished_run(db, partner)
    partner.company_name = "Renamed GmbH"
    db.flush()

    assert verify_evidence(db, record_of(db, run))["valid"]


def test_api_returns_and_verifies_the_record(client: TestClient) -> None:
    partner = client.post("/api/v1/partners", json={"vat_number": "ATU12345678"}).json()
    run = client.post(f"/api/v1/partners/{partner['id']}/runs").json()

    record = client.get(f"/api/v1/runs/{run['id']}/evidence").json()
    check = client.get(f"/api/v1/runs/{run['id']}/evidence/verify").json()

    expected = hashlib.sha256(record["canonical_json"].encode()).hexdigest()
    assert record["content_hash"] == expected
    # Name and e-mail come from the token of the user who started the run.
    assert record["content"]["started_by"] == {
        "type": "user",
        "id": "user-1",
        "name": "Anna Muster",
        "email": "anna@example.com",
    }
    assert '"name":"Anna Muster"' in record["canonical_json"]  # part of the hash
    assert check["valid"] is True
    assert check["stored_hash"] == check["computed_hash"]


def test_token_without_name_and_email_still_works(client: TestClient, tokens) -> None:
    # API tokens don't exist yet; a token without name and e-mail (like a Keycloak
    # service account) is the closest case today.
    client.headers["Authorization"] = (
        f"Bearer {tokens.make(sub='svc-1', name=None, email=None)}"
    )
    partner = client.post("/api/v1/partners", json={"vat_number": "ATU12345678"}).json()
    run = client.post(f"/api/v1/partners/{partner['id']}/runs").json()

    record = client.get(f"/api/v1/runs/{run['id']}/evidence").json()
    check = client.get(f"/api/v1/runs/{run['id']}/evidence/verify").json()

    assert record["content"]["started_by"] == {
        "type": "user",
        "id": "svc-1",
        "name": None,
        "email": None,
    }
    assert check["valid"] is True


def test_very_long_name_and_email_are_cut(client: TestClient, tokens) -> None:
    # Keycloak does not limit the name claim; the run must still start (no 500).
    name = "A" * 1000
    email = "b" * 400 + "@example.com"
    client.headers["Authorization"] = f"Bearer {tokens.make(name=name, email=email)}"
    partner = client.post("/api/v1/partners", json={"vat_number": "ATU12345678"}).json()

    response = client.post(f"/api/v1/partners/{partner['id']}/runs")

    assert response.status_code == 202
    record = client.get(f"/api/v1/runs/{response.json()['id']}/evidence").json()
    started_by = record["content"]["started_by"]
    assert started_by["name"] == "A" * 255
    assert started_by["email"] == email[:320]
    check = client.get(f"/api/v1/runs/{response.json()['id']}/evidence/verify").json()
    assert check["valid"] is True


def test_changed_name_on_the_run_is_found(db: Session) -> None:
    run = finished_run(db, make_partner(db))
    db.execute(
        update(CheckRun)
        .where(CheckRun.id == run.id)
        .values(started_by_name="Someone Else")
    )

    result = verify_evidence(db, record_of(db, run))

    assert result["hash_valid"]
    assert not result["valid"]
    assert result["differences"] == ["started_by"]


def test_other_organisations_record_gives_404(client: TestClient, db: Session) -> None:
    run = finished_run(db, make_partner(db))

    for path in ("evidence", "evidence/verify"):
        response = client.get(f"/api/v1/runs/{run.id}/{path}")
        assert response.status_code == 404
        assert response.json()["detail"]["code"] == "evidence_not_found"


def test_own_organisations_record_is_found(client: TestClient, db: Session) -> None:
    run = finished_run(db, make_partner(db, TEST_ORGANIZATION_ID))

    assert client.get(f"/api/v1/runs/{run.id}/evidence").status_code == 200
