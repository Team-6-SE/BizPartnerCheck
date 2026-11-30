"""Check history (S6.2, T6.2.1): list, filters, user filter and isolation."""

import itertools
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import CheckStatus
from app.checks.history import LEVEL_OF_RANK, overall_rank_of, overall_ranks
from app.checks.overall import Level, Rules, overall_result
from app.db.models import CheckResult, CheckRun, Organization, Partner
from app.tenancy import TEST_ORGANIZATION_ID

NOW = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
SOURCES = ["VIES", "BMF", "HFU"]
URL = "/api/v1/history"


def make_partner(
    db: Session,
    name: str | None = "Muster Bau GmbH",
    vat: str | None = "ATU12345678",
    register: str | None = None,
    organization_id: uuid.UUID = TEST_ORGANIZATION_ID,
    archived: bool = False,
) -> Partner:
    partner = Partner(
        organization_id=organization_id,
        company_name=name,
        vat_number=vat,
        company_register_number=register,
        is_archived=archived,
    )
    db.add(partner)
    db.flush()
    return partner


def make_run(
    db: Session,
    partner: Partner,
    statuses: dict[str, str] | None = None,
    *,
    started_at: datetime = NOW,
    started_by: str | None = "user-1",
    started_by_name: str | None = "Anna Muster",
    started_by_email: str | None = None,
    status: str | None = None,
    sources: list[str] = SOURCES,
) -> CheckRun:
    """A stored run with one result per entry of `statuses` (default: all OK)."""
    if statuses is None:
        statuses = dict.fromkeys(sources, "OK")
    run = CheckRun(
        organization_id=partner.organization_id,
        partner_id=partner.id,
        status=status or "complete",
        sources=sources,
        started_by=started_by,
        started_by_name=started_by_name,
        started_by_email=started_by_email,
        started_at=started_at,
        finished_at=None if status == "running" else started_at + timedelta(seconds=3),
    )
    db.add(run)
    db.flush()
    for source, status_ in statuses.items():
        db.add(
            CheckResult(
                partner_id=partner.id,
                run_id=run.id,
                source=source,
                status=status_,
                checked_at=started_at,
                raw_response={},
            )
        )
    db.flush()
    return run


def ids(response) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["items"]]


def test_empty_history(client: TestClient) -> None:
    response = client.get(URL)

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 20,
        "total_pages": 0,
    }


def test_runs_are_listed_newest_first_with_partner_and_overall(
    client: TestClient, db: Session
) -> None:
    partner = make_partner(db)
    old = make_run(db, partner, started_at=NOW - timedelta(days=1))
    new = make_run(
        db, partner, {"VIES": "FINDING", "BMF": "OK", "HFU": "OK"}, started_at=NOW
    )

    response = client.get(URL)

    assert ids(response) == [str(new.id), str(old.id)]
    first = response.json()["items"][0]
    assert first["company_name"] == "Muster Bau GmbH"
    assert first["vat_number"] == "ATU12345678"
    assert first["status"] == "complete"
    assert first["started_by"] == "user-1"
    assert first["started_by_name"] == "Anna Muster"
    assert first["overall_level"] == "RED"
    assert first["overall_summary"] == "A problem was found by VIES."
    assert response.json()["items"][1]["overall_level"] == "GREEN"


def test_a_running_run_has_no_overall_result(client: TestClient, db: Session) -> None:
    run = make_run(db, make_partner(db), {}, status="running")

    item = client.get(URL).json()["items"][0]

    assert item["id"] == str(run.id)
    assert item["overall_level"] is None
    assert item["overall_summary"] is None


def test_paging(client: TestClient, db: Session) -> None:
    partner = make_partner(db)
    runs = [
        make_run(db, partner, started_at=NOW - timedelta(minutes=i)) for i in range(5)
    ]

    response = client.get(URL, params={"page": 2, "page_size": 2})

    assert ids(response) == [str(runs[2].id), str(runs[3].id)]
    assert response.json()["total"] == 5
    assert response.json()["total_pages"] == 3


def test_filter_by_partner_id_gives_the_partner_history(
    client: TestClient, db: Session
) -> None:
    one = make_partner(db, "One GmbH", "ATU11111111")
    two = make_partner(db, "Two GmbH", "ATU22222222")
    run_one = make_run(db, one)
    make_run(db, two)

    assert ids(client.get(URL, params={"partner_id": str(one.id)})) == [str(run_one.id)]


def test_filter_by_partner_name(client: TestClient, db: Session) -> None:
    bau = make_run(db, make_partner(db, "Muster Bau GmbH", "ATU11111111"))
    make_run(db, make_partner(db, "Elektro Huber", "ATU22222222"))
    percent = make_run(db, make_partner(db, "100% Bio GmbH", "ATU33333333"))

    assert ids(client.get(URL, params={"partner": "bau"})) == [str(bau.id)]
    assert ids(client.get(URL, params={"partner": "100%"})) == [str(percent.id)]


def test_filter_by_identifier_is_normalised(client: TestClient, db: Session) -> None:
    by_vat = make_run(db, make_partner(db, "A", "ATU12345678"))
    by_register = make_run(db, make_partner(db, "B", None, "123456a"))

    assert ids(client.get(URL, params={"identifier": "atu 1234"})) == [str(by_vat.id)]
    assert ids(client.get(URL, params={"identifier": "FN 123456a"})) == [
        str(by_register.id)
    ]
    assert ids(client.get(URL, params={"identifier": "---"})) == []


def test_filter_by_date_range(client: TestClient, db: Session) -> None:
    partner = make_partner(db)
    before = make_run(db, partner, started_at=NOW - timedelta(days=2))
    inside = make_run(db, partner, started_at=NOW)
    at_end = make_run(db, partner, started_at=NOW + timedelta(days=1))

    params = {
        "date_from": (NOW - timedelta(days=1)).isoformat(),
        "date_to": (NOW + timedelta(days=1)).isoformat(),
    }
    assert ids(client.get(URL, params=params)) == [str(inside.id)]
    # Only a start or only an end.
    assert ids(client.get(URL, params={"date_from": NOW.isoformat()})) == [
        str(at_end.id),
        str(inside.id),
    ]
    assert ids(client.get(URL, params={"date_to": NOW.isoformat()})) == [str(before.id)]


def test_a_time_without_time_zone_is_utc(client: TestClient, db: Session) -> None:
    run = make_run(db, make_partner(db), started_at=NOW)

    assert ids(client.get(URL, params={"date_from": "2026-11-20T12:00:00"})) == [
        str(run.id)
    ]
    assert ids(client.get(URL, params={"date_from": "2026-11-20T12:00:01"})) == []


def test_an_empty_date_range_is_refused(client: TestClient) -> None:
    response = client.get(
        URL, params={"date_from": NOW.isoformat(), "date_to": NOW.isoformat()}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_date_range"


def test_filter_by_overall_result(client: TestClient, db: Session) -> None:
    partner = make_partner(db)
    green = make_run(db, partner, started_at=NOW)
    yellow = make_run(
        db,
        partner,
        {"VIES": "OK", "BMF": "REVIEW", "HFU": "OK"},
        started_at=NOW - timedelta(minutes=1),
    )
    red = make_run(
        db,
        partner,
        {"VIES": "OK", "BMF": "FINDING", "HFU": "ERROR"},
        started_at=NOW - timedelta(minutes=2),
    )
    # A source without a result: missing information.
    missing = make_run(
        db,
        partner,
        {"VIES": "OK", "BMF": "OK"},
        started_at=NOW - timedelta(minutes=3),
        status="incomplete",
    )
    make_run(db, partner, {}, status="running", started_at=NOW - timedelta(minutes=4))

    assert ids(client.get(URL, params={"overall": "GREEN"})) == [str(green.id)]
    assert ids(client.get(URL, params={"overall": "RED"})) == [str(red.id)]
    assert ids(client.get(URL, params={"overall": "YELLOW"})) == [
        str(yellow.id),
        str(missing.id),
    ]
    assert ids(client.get(URL, params=[("overall", "GREEN"), ("overall", "RED")])) == [
        str(green.id),
        str(red.id),
    ]
    assert client.get(URL, params={"overall": "BLUE"}).status_code == 422


def test_filter_by_user(client: TestClient, db: Session) -> None:
    partner = make_partner(db)
    anna = make_run(db, partner, started_by="user-1", started_at=NOW)
    make_run(db, partner, started_by="user-2", started_by_name="Ben", started_at=NOW)

    assert ids(client.get(URL, params={"started_by": "user-1"})) == [str(anna.id)]


def test_filters_can_be_combined(client: TestClient, db: Session) -> None:
    one = make_partner(db, "One GmbH", "ATU11111111")
    two = make_partner(db, "Two GmbH", "ATU22222222")
    wanted = make_run(db, one, {"VIES": "FINDING", "BMF": "OK", "HFU": "OK"})
    make_run(db, one)
    make_run(db, two, {"VIES": "FINDING", "BMF": "OK", "HFU": "OK"})
    make_run(
        db,
        one,
        {"VIES": "FINDING", "BMF": "OK", "HFU": "OK"},
        started_by="user-2",
    )

    params = {"partner": "one", "overall": "RED", "started_by": "user-1"}
    assert ids(client.get(URL, params=params)) == [str(wanted.id)]


def test_runs_of_archived_partners_stay_in_the_history(
    client: TestClient, db: Session
) -> None:
    run = make_run(db, make_partner(db, archived=True))

    items = client.get(URL).json()["items"]

    assert [item["id"] for item in items] == [str(run.id)]
    assert items[0]["partner_archived"] is True


def test_users_lists_everyone_who_started_runs(client: TestClient, db: Session) -> None:
    partner = make_partner(db)
    make_run(db, partner, started_by="user-1", started_by_name="Old Name")
    make_run(
        db,
        partner,
        started_by="user-1",
        started_by_name="Anna Muster",
        started_at=NOW + timedelta(hours=1),
    )
    make_run(db, partner, started_by="user-2", started_by_name="Ben Bauer")
    # A run from before names were stored: the older name is kept.
    make_run(
        db,
        partner,
        started_by="user-2",
        started_by_name=None,
        started_at=NOW + timedelta(hours=2),
    )
    make_run(db, partner, started_by="user-3", started_by_name=None)
    make_run(db, partner, started_by=None, started_by_name=None)

    response = client.get(f"{URL}/users")

    assert response.status_code == 200
    assert response.json() == [
        {"id": "user-1", "name": "Anna Muster"},
        {"id": "user-2", "name": "Ben Bauer"},
        {"id": "user-3", "name": None},
    ]


def test_a_new_run_stores_the_name_of_who_started_it(
    client: TestClient, db: Session
) -> None:
    created = client.post("/api/v1/partners", json={"vat_number": "ATU12345678"})
    started = client.post(f"/api/v1/partners/{created.json()['id']}/runs")
    assert started.status_code == 202, started.text

    item = client.get(URL).json()["items"][0]

    assert item["id"] == started.json()["id"]
    assert item["started_by"] == "user-1"
    assert item["started_by_name"] == "Anna Muster"
    detail = client.get(f"/api/v1/runs/{item['id']}").json()
    assert detail["started_by_name"] == "Anna Muster"


def test_without_a_name_the_e_mail_is_shown(client: TestClient, db: Session) -> None:
    run = make_run(
        db,
        make_partner(db),
        started_by="user-9",
        started_by_name=None,
        started_by_email="nora@example.com",
    )

    item = client.get(URL).json()["items"][0]
    detail = client.get(f"/api/v1/runs/{run.id}").json()
    users = client.get(f"{URL}/users").json()

    assert item["started_by_name"] == "nora@example.com"
    assert detail["started_by_name"] == "nora@example.com"
    assert users == [{"id": "user-9", "name": "nora@example.com"}]


# --- Roles and isolation -------------------------------------------------------


def test_a_reviewer_can_read_the_history(
    client: TestClient, db: Session, tokens
) -> None:
    make_run(db, make_partner(db))
    token = tokens.make(extra={"realm_access": {"roles": ["reviewer"]}})
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get(URL, headers=headers).status_code == 200
    assert client.get(f"{URL}/users", headers=headers).status_code == 200


def test_without_a_business_role_the_history_is_refused(
    client: TestClient, tokens
) -> None:
    token = tokens.make(extra={"realm_access": {"roles": []}})
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get(URL, headers=headers).status_code == 403


def test_without_sign_in_the_history_is_refused(anonymous_client: TestClient) -> None:
    assert anonymous_client.get(URL).status_code == 401


def test_other_organisations_see_none_of_it(
    client: TestClient, db: Session, tokens
) -> None:
    partner = make_partner(db)
    make_run(db, partner)
    other = Organization(name="Other customer")
    db.add(other)
    db.flush()
    other_run = make_run(db, make_partner(db, organization_id=other.id))
    token = tokens.make(extra={"organization_id": str(other.id)})
    headers = {"Authorization": f"Bearer {token}"}

    # Not even with our partner's ID.
    assert (
        ids(client.get(URL, params={"partner_id": str(partner.id)}, headers=headers))
        == []
    )
    assert ids(client.get(URL, headers=headers)) == [str(other_run.id)]
    assert client.get(f"{URL}/users", headers=headers).json() == [
        {"id": "user-1", "name": "Anna Muster"}
    ]


# --- SQL and Python give the same overall result ------------------------------

STATUS_CHOICES = [None, *(status.value for status in CheckStatus)]


@pytest.mark.parametrize(
    "rules",
    [
        Rules(),
        Rules.from_env({"OVERALL_LEVEL_REVIEW": "RED"}),
        Rules.from_env({"OVERALL_LEVEL_OK": "YELLOW", "OVERALL_LEVEL_ERROR": "RED"}),
        Rules.from_env({"OVERALL_LEVEL_NOT_APPLICABLE": "RED"}),
    ],
    ids=["default", "review-red", "ok-yellow", "not-applicable-red"],
)
def test_sql_overall_rank_matches_the_rules(db: Session, rules: Rules) -> None:
    """Every combination of two sources (None: no result) gives the same level."""
    partner = make_partner(db)
    expected: dict[uuid.UUID, Level] = {}
    for first, second in itertools.product(STATUS_CHOICES, repeat=2):
        statuses = {
            source: value
            for source, value in (("VIES", first), ("BMF", second))
            if value is not None
        }
        run = make_run(db, partner, statuses, sources=["VIES", "BMF"])
        expected[run.id] = overall_result(["VIES", "BMF"], statuses, rules).level

    ranks = overall_ranks(TEST_ORGANIZATION_ID, rules)
    rows = db.execute(
        select(CheckRun.id, overall_rank_of(ranks))
        .outerjoin(ranks, ranks.c.run_id == CheckRun.id)
        .where(CheckRun.id.in_(expected))
    ).all()

    assert {run_id: LEVEL_OF_RANK[rank] for run_id, rank in rows} == expected
