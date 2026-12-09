from datetime import date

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
