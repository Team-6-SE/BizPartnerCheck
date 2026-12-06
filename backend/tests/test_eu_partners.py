"""Partners from other EU countries (S5.4): only VIES (and the BMF list) apply."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.bmf.importer import run_import
from app.checks.evidence import verify_evidence
from app.checks.overall import register_sources_apply
from app.db.models import EvidenceRecord
from app.partners.vat import is_foreign, vat_country

SAMPLE = Path(__file__).parent / "fixtures" / "bmf_feed_sample.xml"
# Register number 246810b and the VAT numbers below are not on the sample BMF list.
AUSTRIAN_SOURCES = ("HFU", "FIRMENBUCH", "GISA")


@pytest.fixture
def all_sources(monkeypatch: pytest.MonkeyPatch, db: Session) -> None:
    """Every source is part of the run, and the BMF list is imported (else BMF gives ERROR)."""
    monkeypatch.setenv("FIRMENBUCH_API_KEY", "test-key")
    monkeypatch.setenv("GISA_API_KEY", "test-key")
    imported = datetime.now(UTC) - timedelta(hours=1)
    record = run_import(
        db, SAMPLE.read_bytes(), trigger="schedule", now=lambda: imported
    )
    assert record.status == "SUCCESS"


def set_organization_vat(client: TestClient, admin_token: str) -> None:
    response = client.put(
        "/api/v1/organization",
        json={"vat_number": "ATU99999999"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200, response.text


def run_for(client: TestClient, **partner: str) -> dict:
    created = client.post("/api/v1/partners", json=partner)
    assert created.status_code == 201, created.text
    started = client.post(f"/api/v1/partners/{created.json()['id']}/runs").json()
    return client.get(f"/api/v1/runs/{started['id']}").json()


def results_of(run: dict) -> dict[str, dict]:
    return {r["source"]: r for r in run["results"]}


@pytest.mark.usefixtures("all_sources")
def test_german_partner_gets_vies_and_not_applicable_for_austrian_sources(
    client: TestClient, fake_vies, fake_hfu, fake_firmenbuch, fake_gisa
) -> None:
    run = run_for(client, vat_number="DE123456789")

    results = results_of(run)
    assert results["VIES"]["status"] == "OK"
    assert fake_vies.checked == ["DE123456789"]
    for source in AUSTRIAN_SOURCES:
        assert results[source]["status"] == "NOT_APPLICABLE"
        assert results[source]["message"].startswith("Only for Austrian companies.")
        assert "from Germany" in results[source]["message"]
    # The Austrian sources were not asked at all.
    assert fake_hfu.checked == []
    assert fake_firmenbuch.checked == []
    assert fake_gisa.checked == []


@pytest.mark.usefixtures("all_sources")
def test_german_partner_with_valid_vat_number_is_complete_and_green(
    client: TestClient,
) -> None:
    run = run_for(client, vat_number="DE123456789")

    assert run["status"] == "complete"  # NOT_APPLICABLE does not make it incomplete
    assert run["overall"]["level"] == "GREEN"
    assert (
        "No problems were found by VIES and the BMF list." in run["overall"]["summary"]
    )
    assert run["overall"]["not_checked"] == []


@pytest.mark.usefixtures("all_sources")
def test_foreign_partner_with_register_number_is_not_asked_in_austrian_registers(
    client: TestClient, fake_firmenbuch, fake_gisa
) -> None:
    run = run_for(client, vat_number="DE123456789", company_register_number="246810b")

    results = results_of(run)
    assert results["FIRMENBUCH"]["status"] == "NOT_APPLICABLE"
    assert results["GISA"]["status"] == "NOT_APPLICABLE"
    assert fake_firmenbuch.checked == []
    assert fake_gisa.checked == []
    assert run["overall"]["level"] == "GREEN"


def test_foreign_partner_without_register_sources_set_up_has_no_not_set_up_note(
    client: TestClient,
) -> None:
    # Firmenbuch and GISA are not set up here; for a foreign partner they do not apply
    # anyway, so the result must not say "not set up on this server".
    run = run_for(client, vat_number="DE123456789", company_register_number="246810b")

    assert run["overall"]["not_checked"] == []
    assert "not set up" not in run["overall"]["summary"]


@pytest.mark.usefixtures("all_sources")
def test_austrian_partner_behaves_as_before(
    client: TestClient, admin_token: str, fake_hfu, fake_firmenbuch, fake_gisa
) -> None:
    set_organization_vat(client, admin_token)

    run = run_for(client, vat_number="ATU12345678", company_register_number="246810b")

    results = results_of(run)
    assert {source: r["status"] for source, r in results.items()} == {
        "VIES": "OK",
        "BMF": "OK",
        "HFU": "OK",
        "FIRMENBUCH": "OK",
        "GISA": "OK",
    }
    assert fake_hfu.checked == ["ATU12345678"]
    assert fake_firmenbuch.checked == ["246810b"]
    assert fake_gisa.checked == ["246810b"]
    assert run["overall"]["level"] == "GREEN"


@pytest.mark.usefixtures("all_sources")
def test_evidence_record_of_a_foreign_partner_holds_the_reason(
    client: TestClient, db: Session
) -> None:
    run = run_for(client, vat_number="FR12345678901")

    record = db.scalar(select(EvidenceRecord).where(EvidenceRecord.run_id == run["id"]))
    content = json.loads(record.content)
    hfu = next(r for r in content["results"] if r["source"] == "HFU")
    assert hfu["status"] == "NOT_APPLICABLE"
    assert hfu["raw_answer"] == {
        "notApplicable": "not an Austrian company",
        "country": "FR",
    }
    assert "from France" in hfu["explanation"]
    assert verify_evidence(db, record)["valid"]


def test_country_rules() -> None:
    assert vat_country("DE123456789") == "DE"
    assert vat_country(None) is None
    assert is_foreign("DE123456789")
    assert is_foreign("EL123456789")
    assert not is_foreign("ATU12345678")
    # Added by the Austrian company register number only.
    assert not is_foreign(None)

    assert register_sources_apply("ATU12345678", "246810b")
    assert register_sources_apply(None, "246810b")
    assert not register_sources_apply("DE123456789", "246810b")
    assert not register_sources_apply("ATU12345678", None)
