"""Retention, export and deletion of an organisation's data (S6.5)."""

import csv
import hashlib
import io
import json
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.adapters.base import CheckStatus, SourceResult
from app.api_tokens.keycloak import get_token_clients
from app.checks.runs import finish_run, start_run
from app.db.models import (
    ApiToken,
    CheckNote,
    CheckResult,
    CheckRun,
    EvidenceRecord,
    Organization,
    Partner,
    SecurityEvent,
)
from app.errors import api_error
from app.main import app
from app.organization.data import apply_retention, retention_cutoff
from app.tenancy import TEST_ORGANIZATION_ID
from app.users.directory import get_directory

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
OLD = datetime(2019, 1, 15, 9, 0, tzinfo=UTC)  # more than 7 years before NOW
RECENT = datetime(2026, 11, 28, 9, 0, tzinfo=UTC)


class FakeDirectory:
    def __init__(self, users: list[str] | None = None, fail: bool = False) -> None:
        self.users = users or []
        self.fail = fail
        self.deleted: list[str] = []

    def list_users(self, _organization_id) -> list[dict[str, Any]]:
        if self.fail:
            raise api_error(503, "directory_unavailable", "Keycloak is down.")
        return [{"id": user} for user in self.users]

    def delete(self, user_id: str) -> None:
        self.deleted.append(user_id)


class FakeTokenClients:
    def __init__(self) -> None:
        self.deleted: list[str] = []

    def delete_quietly(self, keycloak_uuid: str) -> None:
        self.deleted.append(keycloak_uuid)


@pytest.fixture
def keycloak(
    anonymous_client: TestClient,
) -> Iterator[tuple[FakeDirectory, FakeTokenClients]]:
    directory, clients = FakeDirectory(["user-1", "admin-1"]), FakeTokenClients()
    app.dependency_overrides[get_directory] = lambda: directory
    app.dependency_overrides[get_token_clients] = lambda: clients
    yield directory, clients


def as_admin(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def make_partner(
    db: Session, organization_id=TEST_ORGANIZATION_ID, vat="ATU33864707"
) -> Partner:
    partner = Partner(
        organization_id=organization_id, vat_number=vat, company_name="Muster Bau GmbH"
    )
    db.add(partner)
    db.flush()
    return partner


def finished_at(
    db: Session, partner: Partner, when: datetime, note: str | None = None
) -> CheckRun:
    """A finished run (with record) at `when`, optionally with a note."""
    run = start_run(
        db,
        organization_id=partner.organization_id,
        partner_id=partner.id,
        sources=["VIES"],
        started_by="user-1",
        started_by_name="Anna Muster",
        started_by_email="anna@example.com",
    )
    run.started_at = when - timedelta(seconds=5)
    db.commit()
    answer = SourceResult(
        "VIES", CheckStatus.OK, "VIES confirms the number.", when, None, {"ok": 1}
    )
    finish_run(db, run, [answer], now=when)
    if note:
        db.add(
            CheckNote(
                organization_id=partner.organization_id,
                run_id=run.id,
                decision="APPROVED",
                text=note,
                author_type="user",
                author_id="user-1",
                author_name="Anna Muster",
                author_email="anna@example.com",
                created_at=when,
            )
        )
        db.flush()
    return run


def count(db: Session, model, *where) -> int:
    return len(db.scalars(select(model).where(*where)).all())


# --- retention ----------------------------------------------------------------------


def test_cutoff_is_the_same_day_years_ago() -> None:
    assert retention_cutoff(NOW, 7) == datetime(2019, 12, 6, 12, 0, tzinfo=UTC)
    leap = datetime(2028, 2, 29, tzinfo=UTC)
    assert retention_cutoff(leap, 7) == datetime(2021, 2, 28, tzinfo=UTC)


def test_old_records_are_deleted_and_new_ones_stay(db: Session) -> None:
    partner = make_partner(db)
    old = finished_at(db, partner, OLD, note="Approved in 2019.")
    new = finished_at(db, partner, RECENT, note="Approved now.")

    counts = apply_retention(db, now=NOW, years=7)

    assert counts == {"notes": 1, "results": 1, "evidence_records": 1, "runs": 1}
    assert db.get(CheckRun, old.id) is None
    assert count(db, EvidenceRecord, EvidenceRecord.run_id == old.id) == 0
    assert count(db, CheckResult, CheckResult.run_id == old.id) == 0
    assert count(db, CheckNote, CheckNote.run_id == old.id) == 0
    # The recent run is untouched, and so is the partner.
    assert db.get(CheckRun, new.id) is not None
    assert count(db, EvidenceRecord, EvidenceRecord.run_id == new.id) == 1
    assert count(db, CheckNote, CheckNote.run_id == new.id) == 1
    assert db.get(Partner, partner.id) is not None


def test_running_runs_and_recent_single_checks_stay(db: Session) -> None:
    partner = make_partner(db)
    running = start_run(
        db,
        organization_id=partner.organization_id,
        partner_id=partner.id,
        sources=["VIES"],
        started_by="user-1",
    )
    running.started_at = OLD
    db.add(
        CheckResult(
            partner_id=partner.id,
            source="VIES",
            status="OK",
            raw_response={},
            checked_at=OLD,
        )
    )
    db.add(
        CheckResult(
            partner_id=partner.id,
            source="VIES",
            status="OK",
            raw_response={},
            checked_at=RECENT,
        )
    )
    db.commit()

    counts = apply_retention(db, now=NOW, years=7)

    assert db.get(CheckRun, running.id) is not None
    # The old single-source check (from before check runs) is deleted, the new one stays.
    assert counts["results"] == 1
    assert count(db, CheckResult, CheckResult.run_id.is_(None)) == 1


def test_trigger_still_blocks_deletes_outside_retention(db: Session) -> None:
    partner = make_partner(db)
    finished_at(db, partner, OLD)
    finished_at(db, partner, RECENT)

    apply_retention(db, now=NOW, years=7)

    # The permission was only on for the retention's own DELETE.
    with pytest.raises(DBAPIError, match="append-only"), db.begin_nested():
        db.execute(text("DELETE FROM evidence_records"))
    with pytest.raises(DBAPIError, match="append-only"), db.begin_nested():
        db.execute(text("TRUNCATE evidence_records"))


def test_retention_period_comes_from_the_environment(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert client.get("/api/v1/organization").json()["retention_years"] == 7
    monkeypatch.setenv("EVIDENCE_RETENTION_YEARS", "10")
    assert client.get("/api/v1/organization").json()["retention_years"] == 10


# --- export -------------------------------------------------------------------------


def read_zip(data: bytes) -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BytesIO(data))


@pytest.mark.parametrize(
    ("lang", "title"), [("en", "Check report"), ("de", "Prüfbericht")]
)
def test_export_contains_json_csv_and_pdfs(
    client: TestClient, db: Session, admin_token: str, lang: str, title: str
) -> None:
    partner = make_partner(db)
    runs = [
        finished_at(db, partner, RECENT, note="OK to sign."),
        finished_at(db, partner, NOW),
    ]
    other = make_partner(db, organization_id=_other_org(db), vat="DE123456789")
    finished_at(db, other, RECENT)

    response = client.get(
        "/api/v1/organization/export",
        params={"lang": lang},
        headers=as_admin(admin_token),
    )

    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/zip"
    archive = read_zip(response.content)
    names = archive.namelist()
    assert "checks.json" in names and "checks.csv" in names
    pdfs = [
        name for name in names if name.startswith("reports/") and name.endswith(".pdf")
    ]
    assert len(pdfs) == 2  # only our organisation's checks

    exported = json.loads(archive.read("checks.json"))
    assert {c["run_id"] for c in exported["checks"]} == {str(run.id) for run in runs}
    for check in exported["checks"]:
        # Every record can still be verified from the export alone.
        assert (
            hashlib.sha256(check["canonical_json"].encode()).hexdigest()
            == check["content_hash"]
        )
    with_note = next(c for c in exported["checks"] if c["run_id"] == str(runs[0].id))
    assert with_note["notes"][0]["text"] == "OK to sign."
    assert with_note["notes"][0]["decision"] == "APPROVED"

    rows = list(
        csv.DictReader(io.StringIO(archive.read("checks.csv").decode("utf-8-sig")))
    )
    assert {row["run_id"] for row in rows} == {str(run.id) for run in runs}
    assert (
        next(r for r in rows if r["run_id"] == str(runs[0].id))["latest_decision"]
        == "APPROVED"
    )

    pdf_text = " ".join(
        PdfReader(io.BytesIO(archive.read(pdfs[0]))).pages[0].extract_text().split()
    )
    assert title in pdf_text


def test_export_is_in_the_security_log(
    client: TestClient, db: Session, admin_token: str
) -> None:
    finished_at(db, make_partner(db), RECENT)

    client.get("/api/v1/organization/export", headers=as_admin(admin_token))

    event = db.scalar(
        select(SecurityEvent).where(SecurityEvent.event_type == "DATA_EXPORTED")
    )
    assert event.details["export"] == "all_checks"
    assert event.details["checks"] == 1


# --- permissions ----------------------------------------------------------------------


def test_non_admins_get_403(client: TestClient, keycloak) -> None:
    # The default test user is a checker.
    assert client.get("/api/v1/organization/export").status_code == 403
    response = client.post(
        "/api/v1/organization/delete", json={"confirm_name": "Test organization"}
    )
    assert response.status_code == 403


# --- delete organisation --------------------------------------------------------------


def _other_org(db: Session) -> Any:
    other = Organization(name="Other organisation")
    db.add(other)
    db.flush()
    return other.id


def _token(db: Session, organization_id, uuid_text: str) -> ApiToken:
    token = ApiToken(
        organization_id=organization_id,
        name="SAP",
        scope="checker",
        client_id=f"api-token-{uuid_text}",
        keycloak_client_uuid=f"kc-{uuid_text}",
        created_by_id="admin-1",
        expires_at=NOW + timedelta(days=30),
    )
    db.add(token)
    db.flush()
    return token


def test_delete_needs_the_exact_name(
    client: TestClient, db: Session, admin_token: str, keycloak
) -> None:
    run = finished_at(db, make_partner(db), RECENT)

    response = client.post(
        "/api/v1/organization/delete",
        json={"confirm_name": "Test org"},
        headers=as_admin(admin_token),
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "delete_confirmation_mismatch"
    assert db.get(Organization, TEST_ORGANIZATION_ID) is not None
    assert db.get(CheckRun, run.id) is not None


def test_delete_removes_everything_of_this_organisation_only(
    client: TestClient, db: Session, admin_token: str, keycloak
) -> None:
    directory, clients = keycloak
    partner = make_partner(db)
    run = finished_at(db, partner, RECENT, note="Approved.")
    _token(db, TEST_ORGANIZATION_ID, "a")
    db.add(
        SecurityEvent(
            organization_id=TEST_ORGANIZATION_ID,
            occurred_at=NOW,
            event_type="SIGN_IN",
            source="app",
        )
    )
    other_id = _other_org(db)
    other_run = finished_at(
        db,
        make_partner(db, organization_id=other_id, vat="DE123456789"),
        RECENT,
        note="Theirs.",
    )
    db.flush()

    response = client.post(
        "/api/v1/organization/delete",
        json={"confirm_name": "Test organization"},
        headers=as_admin(admin_token),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["deleted"]["runs"] == 1
    assert body["deleted"]["notes"] == 1
    assert body["users_removed"] == 2
    db.expire_all()
    assert db.get(Organization, TEST_ORGANIZATION_ID) is None
    assert db.get(CheckRun, run.id) is None
    assert db.get(Partner, partner.id) is None
    for model in (EvidenceRecord, CheckNote, ApiToken, SecurityEvent):
        assert count(db, model, model.organization_id == TEST_ORGANIZATION_ID) == 0
    # Keycloak: the users' accounts and the token clients are removed.
    assert directory.deleted == ["user-1", "admin-1"]
    assert clients.deleted == ["kc-a"]
    # The other organisation keeps everything.
    assert db.get(CheckRun, other_run.id) is not None
    assert count(db, EvidenceRecord, EvidenceRecord.organization_id == other_id) == 1
    assert count(db, CheckNote, CheckNote.organization_id == other_id) == 1
    # The deletion itself stays on record (not tied to the deleted organisation).
    event = db.scalar(
        select(SecurityEvent).where(SecurityEvent.event_type == "ORGANIZATION_DELETED")
    )
    assert event.organization_id is None
    assert event.details["organization_id"] == str(TEST_ORGANIZATION_ID)
    assert event.actor_id == "admin-1"


def test_delete_waits_for_running_checks(
    client: TestClient, db: Session, admin_token: str, keycloak
) -> None:
    partner = make_partner(db)
    start_run(
        db,
        organization_id=partner.organization_id,
        partner_id=partner.id,
        sources=["VIES"],
        started_by="u",
    )
    db.commit()

    response = client.post(
        "/api/v1/organization/delete",
        json={"confirm_name": "Test organization"},
        headers=as_admin(admin_token),
    )

    assert response.status_code == 409
    assert db.get(Organization, TEST_ORGANIZATION_ID) is not None


def test_nothing_is_deleted_when_keycloak_is_down(
    client: TestClient, db: Session, admin_token: str, keycloak
) -> None:
    directory, _ = keycloak
    directory.fail = True
    run = finished_at(db, make_partner(db), RECENT)

    response = client.post(
        "/api/v1/organization/delete",
        json={"confirm_name": "Test organization"},
        headers=as_admin(admin_token),
    )

    assert response.status_code == 503
    assert db.get(Organization, TEST_ORGANIZATION_ID) is not None
    assert db.get(CheckRun, run.id) is not None
