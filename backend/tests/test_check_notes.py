"""Notes and decisions on a check run (S6.4)."""

import io

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.checks.runs import start_run
from app.db.models import SecurityEvent
from app.reports.pdf import time_text
from tests.test_evidence_records import finished_run, make_partner


def pdf_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return " ".join(" ".join(page.extract_text() for page in reader.pages).split())


def finished_run_id(client: TestClient) -> str:
    partner = client.post("/api/v1/partners", json={"vat_number": "ATU12345678"}).json()
    run = client.post(f"/api/v1/partners/{partner['id']}/runs").json()
    assert client.get(f"/api/v1/runs/{run['id']}").json()["status"] != "running"
    return run["id"]


def add_note(client: TestClient, run_id: str, **body):
    return client.post(f"/api/v1/runs/{run_id}/notes", json=body)


def test_add_and_list_a_decision_with_author_and_time(client: TestClient) -> None:
    run_id = finished_run_id(client)

    response = add_note(
        client, run_id, decision="APPROVED", text="VIES valid, OK to sign."
    )

    assert response.status_code == 201, response.text
    note = response.json()
    assert note["decision"] == "APPROVED"
    assert note["text"] == "VIES valid, OK to sign."
    # The author comes from the sign-in token.
    assert note["author"] == {
        "type": "user",
        "id": "user-1",
        "name": "Anna Muster",
        "email": "anna@example.com",
    }
    assert note["created_at"]
    listed = client.get(f"/api/v1/runs/{run_id}/notes").json()
    assert listed == [note]


def test_a_decision_is_in_the_security_log(client: TestClient, db: Session) -> None:
    run_id = finished_run_id(client)

    note = add_note(client, run_id, decision="REJECTED", text="BMF finding.").json()

    events = db.scalars(
        select(SecurityEvent).where(SecurityEvent.event_type == "CHECK_DECISION")
    ).all()
    assert len(events) == 1
    assert events[0].actor_id == "user-1"
    assert events[0].details["decision"] == "REJECTED"
    assert events[0].details["run_id"] == run_id
    assert events[0].details["note_id"] == note["id"]
    assert 'Decision "Rejected"' in events[0].details["summary"]


def test_a_plain_note_is_not_in_the_security_log(
    client: TestClient, db: Session
) -> None:
    run_id = finished_run_id(client)

    add_note(client, run_id, text="Called the partner.")

    assert (
        db.scalar(
            select(SecurityEvent).where(SecurityEvent.event_type == "CHECK_DECISION")
        )
        is None
    )


def test_notes_are_listed_oldest_first(client: TestClient) -> None:
    run_id = finished_run_id(client)

    add_note(client, run_id, decision="ON_HOLD", text="Waiting for the HFU answer.")
    add_note(client, run_id, text="HFU confirmed by phone.")
    add_note(client, run_id, decision="APPROVED")

    listed = client.get(f"/api/v1/runs/{run_id}/notes").json()
    assert [n["decision"] for n in listed] == ["ON_HOLD", None, "APPROVED"]
    assert listed[1]["text"] == "HFU confirmed by phone."
    assert listed[2]["text"] is None


@pytest.mark.parametrize(
    "body",
    [{}, {"text": "   "}, {"decision": "MAYBE"}, {"text": "x" * 2001}],
)
def test_invalid_notes_are_refused(client: TestClient, body: dict) -> None:
    run_id = finished_run_id(client)

    response = add_note(client, run_id, **body)

    assert response.status_code == 422
    assert client.get(f"/api/v1/runs/{run_id}/notes").json() == []


def test_notes_cannot_be_changed_or_deleted(client: TestClient) -> None:
    run_id = finished_run_id(client)
    note = add_note(client, run_id, text="First note").json()

    assert client.put(f"/api/v1/runs/{run_id}/notes", json={}).status_code == 405
    assert client.delete(f"/api/v1/runs/{run_id}/notes").status_code == 405
    assert client.delete(f"/api/v1/runs/{run_id}/notes/{note['id']}").status_code == 404
    assert client.get(f"/api/v1/runs/{run_id}/notes").json() == [note]


def test_reviewer_can_read_but_not_add(client: TestClient, tokens) -> None:
    run_id = finished_run_id(client)
    add_note(client, run_id, decision="REJECTED", text="BMF finding.")
    reviewer = {
        "Authorization": "Bearer "
        + tokens.make(sub="rev-1", extra={"realm_access": {"roles": ["reviewer"]}})
    }

    listed = client.get(f"/api/v1/runs/{run_id}/notes", headers=reviewer)
    added = client.post(
        f"/api/v1/runs/{run_id}/notes", json={"text": "Agree."}, headers=reviewer
    )

    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert added.status_code == 403


def test_other_organisations_run_gives_404(client: TestClient, db: Session) -> None:
    run = finished_run(db, make_partner(db))  # a new organisation, not the token's

    assert client.get(f"/api/v1/runs/{run.id}/notes").status_code == 404
    response = add_note(client, str(run.id), text="Not mine.")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "run_not_found"


def test_no_notes_on_a_running_run(client: TestClient, db: Session) -> None:
    from app.tenancy import TEST_ORGANIZATION_ID

    partner = make_partner(db, TEST_ORGANIZATION_ID)
    run = start_run(
        db,
        organization_id=partner.organization_id,
        partner_id=partner.id,
        sources=["VIES"],
        started_by="user-1",
    )
    db.commit()

    response = add_note(client, str(run.id), decision="APPROVED")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "run_running"


def test_evidence_record_and_hash_do_not_change(client: TestClient) -> None:
    run_id = finished_run_id(client)
    before = client.get(f"/api/v1/runs/{run_id}/evidence").json()

    add_note(client, run_id, decision="REJECTED", text="Rejected after review.")

    after = client.get(f"/api/v1/runs/{run_id}/evidence").json()
    check = client.get(f"/api/v1/runs/{run_id}/evidence/verify").json()
    assert after["content_hash"] == before["content_hash"]
    assert after["canonical_json"] == before["canonical_json"]
    assert "Rejected after review." not in after["canonical_json"]
    assert check["valid"] is True


@pytest.mark.parametrize(
    ("lang", "heading", "decision", "info"),
    [
        ("en", "Notes and decisions", "Approved", "not part of the record"),
        (
            "de",
            "Notizen und Entscheidungen",
            "Freigegeben",
            "nicht Teil des Datensatzes",
        ),
    ],
)
def test_notes_are_in_the_pdf(
    client: TestClient, lang: str, heading: str, decision: str, info: str
) -> None:
    run_id = finished_run_id(client)
    note = add_note(
        client, run_id, decision="APPROVED", text="Checked by phone too."
    ).json()
    record = client.get(f"/api/v1/runs/{run_id}/evidence").json()

    response = client.get(f"/api/v1/runs/{run_id}/report.pdf", params={"lang": lang})

    assert response.status_code == 200
    pdf = pdf_text(response.content)
    assert heading in pdf
    assert info in pdf
    assert decision in pdf
    assert "Checked by phone too." in pdf
    assert "Anna Muster (anna@example.com)" in pdf
    created = note["created_at"].replace("+00:00", "Z")
    assert time_text(created, lang) in pdf
    # The hash printed is still the hash of the record only.
    assert record["content_hash"] in pdf


def test_pdf_without_notes_has_no_notes_section(client: TestClient) -> None:
    run_id = finished_run_id(client)

    pdf = pdf_text(client.get(f"/api/v1/runs/{run_id}/report.pdf").content)

    assert "Notes and decisions" not in pdf
