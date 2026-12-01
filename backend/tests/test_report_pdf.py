"""PDF proof report from the stored evidence record (S6.3)."""

import io
import json

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import EvidenceRecord, SecurityEvent
from app.reports.pdf import DISCLAIMER_DE, person_text, status_word, time_text
from tests.test_evidence_records import finished_run, make_partner

COMPANY = "Łódź Budowa Sp. z o.o. – Müller"


def pdf_text(data: bytes) -> str:
    """All text of the PDF with single spaces (long lines are wrapped in the PDF)."""
    reader = PdfReader(io.BytesIO(data))
    return " ".join(" ".join(page.extract_text() for page in reader.pages).split())


def one_line(value: str) -> str:
    return " ".join(value.split())


def run_via_api(client: TestClient) -> str:
    partner = client.post(
        "/api/v1/partners", json={"vat_number": "ATU12345678", "company_name": COMPANY}
    ).json()
    return client.post(f"/api/v1/partners/{partner['id']}/runs").json()["id"]


def download(client: TestClient, run_id: str, lang: str = "en"):
    return client.get(f"/api/v1/runs/{run_id}/report.pdf", params={"lang": lang})


@pytest.mark.parametrize("lang", ["en", "de"])
def test_pdf_has_the_same_content_as_the_record(
    client: TestClient, db: Session, lang: str
) -> None:
    run_id = run_via_api(client)
    record = db.scalar(select(EvidenceRecord).where(EvidenceRecord.run_id == run_id))
    content = json.loads(record.content)

    response = download(client, run_id, lang)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    pdf = pdf_text(response.content)
    assert content["record_id"] in pdf
    assert record.content_hash in pdf
    assert time_text(content["recorded_at"], lang) in pdf
    assert time_text(content["started_at"], lang) in pdf
    assert time_text(content["finished_at"], lang) in pdf
    # Who started the check: name and e-mail from the record, not the user ID.
    assert content["started_by"]["name"] == "Anna Muster"
    assert "Anna Muster (anna@example.com)" in pdf
    assert content["started_by"]["id"] not in pdf
    assert COMPANY in pdf
    for result in content["results"]:
        assert result["source"] in pdf
        assert status_word(result["status"], lang) in pdf
        assert time_text(result["retrieved_at"], lang) in pdf
        assert one_line(result["explanation"]) in pdf
    assert one_line(content["overall"]["summary"]) in pdf
    assert one_line(content["overall"]["disclaimer"]) in pdf
    if lang == "de":
        assert one_line(DISCLAIMER_DE) in pdf


def test_times_are_written_for_people() -> None:
    stored = "2026-11-28T18:00:04.123456Z"

    assert time_text(stored, "de") == "28.11.2026, 18:00 UTC"
    assert time_text(stored, "en") == "28 Nov 2026, 18:00 UTC"
    assert time_text("2026-03-05T07:09:00.000000Z", "de") == "05.03.2026, 07:09 UTC"
    assert time_text("2026-03-05T07:09:00.000000Z", "en") == "5 Mar 2026, 07:09 UTC"
    assert time_text(None, "en") is None


def test_person_who_started_the_check() -> None:
    both = {
        "type": "user",
        "id": "u-1",
        "name": "Anna Muster",
        "email": "anna@example.com",
    }

    assert person_text(both, "en") == "Anna Muster (anna@example.com)"
    assert person_text({**both, "email": None}, "en") == "Anna Muster"
    assert person_text({**both, "name": None}, "en") == "anna@example.com"
    # A token without name and e-mail: the user ID is all there is.
    assert person_text({**both, "name": None, "email": None}, "de") == "Benutzer u-1"
    assert person_text({"type": "user", "id": "u-1"}, "en") == "User u-1"


def test_headings_and_file_name_follow_the_language(client: TestClient) -> None:
    run_id = run_via_api(client)

    english = download(client, run_id, "en")
    german = download(client, run_id, "de")

    assert "Check report" in pdf_text(english.content)
    assert "Prüfbericht" in pdf_text(german.content)
    assert "check-report-" in english.headers["content-disposition"]
    assert "pruefbericht-" in german.headers["content-disposition"]


def test_unknown_language_gives_422(client: TestClient) -> None:
    assert download(client, run_via_api(client), "fr").status_code == 422


def test_report_does_not_change_when_the_partner_is_edited(client: TestClient) -> None:
    run_id = run_via_api(client)
    partner_id = client.get(f"/api/v1/runs/{run_id}").json()["partner_id"]
    client.patch(
        f"/api/v1/partners/{partner_id}", json={"company_name": "Renamed GmbH"}
    )

    pdf = pdf_text(download(client, run_id).content)

    assert COMPANY in pdf
    assert "Renamed GmbH" not in pdf


def test_changed_record_gives_no_report(client: TestClient, db: Session) -> None:
    run_id = run_via_api(client)
    # Only possible with the trigger switched off (rolled back after the test).
    db.execute(text("ALTER TABLE evidence_records DISABLE TRIGGER USER"))
    db.execute(
        text("UPDATE evidence_records SET content = replace(content, 'VIES', 'XXXX')")
    )
    db.execute(text("ALTER TABLE evidence_records ENABLE TRIGGER USER"))
    db.expire_all()

    response = download(client, run_id)

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "evidence_tampered"


def test_other_organisations_report_gives_404(client: TestClient, db: Session) -> None:
    run = finished_run(db, make_partner(db))

    assert client.get(f"/api/v1/runs/{run.id}/report.pdf").status_code == 404


def test_download_is_in_the_security_log(client: TestClient, db: Session) -> None:
    run_id = run_via_api(client)

    download(client, run_id, "de")

    event = db.scalar(
        select(SecurityEvent).where(SecurityEvent.event_type == "DATA_EXPORTED")
    )
    assert event.details["export"] == "check_report"
    assert event.details["run_id"] == run_id
    assert event.details["language"] == "de"
