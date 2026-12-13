from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock


from app.checks.person_warning import match_persons


def person(name="Ahmed Ali", role="Manager", source="GISA"):
    return {"name": name, "role": role, "source": source}


def bmf_entry(name="Ahmed Ali", birth_date=date(1980, 1, 1), removed_at=None):
    return {"name": name, "birth_date": birth_date, "removed_at": removed_at}


def test_matching_person():
    result = match_persons([person()], [bmf_entry()])
    assert len(result) == 1
    assert result[0]["status"] == "needs_review"
    assert result[0]["person"] == "Ahmed Ali"
    assert result[0]["role"] == "Manager"


def test_different_person():
    assert match_persons([person()], [bmf_entry("Omar Hassan")]) == []


def test_removed_entry():
    assert match_persons([person()], [bmf_entry(removed_at=date(2026, 1, 1))]) == []


def test_company_entry_not_matched():
    assert match_persons([person()], [bmf_entry(birth_date=None)]) == []


def test_duplicate_entries():
    result = match_persons([person()], [bmf_entry(), bmf_entry()])
    assert len(result) == 1


def test_partial_name_not_matched():
    assert match_persons([person()], [bmf_entry("Ahmed")]) == []


def test_person_warning_from_bmf_database():
    from app.checks.router import _person_warnings

    result = SimpleNamespace(
        source="FIRMENBUCH",
        raw_response={"persons": [{"name": "Ahmed Ali", "role": "Manager"}]},
    )

    db = MagicMock()
    db.scalars.return_value.all.return_value = [
        SimpleNamespace(
            name="Ahmed Ali",
            normalized_name="ahmed ali",
            birth_date=date(1980, 1, 1),
            removed_at=None,
        )
    ]

    warnings = _person_warnings([result], db)

    assert len(warnings) == 1
    assert warnings[0]["person"] == "Ahmed Ali"
    assert warnings[0]["status"] == "needs_review"


def test_real_check_warns_about_bmf_listed_person(
    client, db, fake_firmenbuch, monkeypatch
):
    """Use actual API + fake Firmenbuch adapter + imported BMF list data."""
    from datetime import UTC, datetime, timedelta
    from pathlib import Path

    from app.bmf.importer import run_import

    # The imported fixture includes a listed individual, not just companies.
    feed = Path(__file__).parent / "fixtures" / "bmf_feed_sample.xml"
    imported = datetime.now(UTC) - timedelta(hours=1)
    record = run_import(db, feed.read_bytes(), trigger="schedule", now=lambda: imported)
    assert record.status == "SUCCESS"

    # Enable this source in a full run; conftest already replaces network calls.
    monkeypatch.setenv("FIRMENBUCH_ADAPTER", "fake-ok")
    fake_firmenbuch.answer = {
        **fake_firmenbuch.answer,
        "persons": [{"name": "NOVÁK Péter", "role": "Director", "since": "2020-01-15"}],
    }

    response = client.post(
        "/api/v1/partners", json={"company_register_number": "FN 123456a"}
    )
    assert response.status_code == 201, response.text
    partner_id = response.json()["id"]

    started = client.post(f"/api/v1/partners/{partner_id}/runs")
    assert started.status_code == 202, started.text
    run_id = started.json()["id"]

    fetched = client.get(f"/api/v1/runs/{run_id}")
    assert fetched.status_code == 200, fetched.text
    body = fetched.json()
    assert any(result["source"] == "FIRMENBUCH" for result in body["results"])
    warnings = body["person_warnings"]
    assert any(
        warning["person"] == "NOVÁK Péter"
        and warning["source"] == "FIRMENBUCH"
        and warning["status"] == "needs_review"
        for warning in warnings
    )


def test_firmenbuch_title_and_reordered_name():
    result = match_persons(
        [person("Mag. Péter Novák", "Director", "FIRMENBUCH")],
        [bmf_entry("NOVÁK Péter")],
    )
    assert len(result) == 1
    assert result[0]["person"] == "Mag. Péter Novák"


def test_no_partial_or_corporate_person_match():
    assert match_persons([person("Mag. Péter Novák")], [bmf_entry("NOVÁK")]) == []
    assert (
        match_persons(
            [person("Mag. Péter Novák")], [bmf_entry("NOVÁK Péter", birth_date=None)]
        )
        == []
    )


def test_warning_includes_bmf_entry_details():
    entry = bmf_entry("NOVÁK Péter")
    entry.update(address="Wien", decision_final_on=date(2025, 5, 9))
    result = match_persons([person("Dr. Péter Novák")], [entry])
    assert result[0]["fake_company"] == {
        "name": "NOVÁK Péter",
        "address": "Wien",
        "decision_date": "2025-05-09",
    }
