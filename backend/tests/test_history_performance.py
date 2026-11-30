"""The history loads within 2 seconds with 10,000 runs (S6.2 acceptance criterion).

10,000 runs of 1,000 partners with three results each, a mix of GREEN, YELLOW and
RED. Every filter of the history page is timed through the API, including the
overall result (computed in SQL). Writing the data takes a few seconds, so it only
runs on request:

    RUN_PERFORMANCE_TESTS=1 uv run pytest tests/test_history_performance.py -s

(PowerShell: $env:RUN_PERFORMANCE_TESTS="1"; uv run pytest tests/test_history_performance.py -s)
"""

import os
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, text
from sqlalchemy.orm import Session

from app.db.models import CheckResult, CheckRun, Partner
from app.tenancy import TEST_ORGANIZATION_ID

slow = pytest.mark.skipif(
    not os.environ.get("RUN_PERFORMANCE_TESTS"),
    reason="slow; set RUN_PERFORMANCE_TESTS=1 to run it",
)

RUNS = 10_000
PARTNERS = 1_000
LIMIT_SECONDS = 2.0
START = datetime(2026, 1, 1, tzinfo=UTC)
SOURCES = ["VIES", "BMF", "HFU"]
# Every 7th run has a finding, every 5th a review: all three levels occur.
PATTERNS = [
    ("OK", "OK", "OK"),
    ("OK", "REVIEW", "OK"),
    ("FINDING", "OK", "ERROR"),
]


def fill(db: Session) -> list[uuid.UUID]:
    partner_ids = [uuid.uuid4() for _ in range(PARTNERS)]
    db.execute(
        insert(Partner),
        [
            {
                "id": partner_id,
                "organization_id": TEST_ORGANIZATION_ID,
                "company_name": f"Partner {index:04d} Bau GmbH",
                "vat_number": f"ATU{10_000_000 + index}",
            }
            for index, partner_id in enumerate(partner_ids)
        ],
    )
    runs, results = [], []
    for index in range(RUNS):
        run_id = uuid.uuid4()
        partner_id = partner_ids[index % PARTNERS]
        started = START + timedelta(minutes=30 * index)
        pattern = PATTERNS[2 if index % 7 == 0 else 1 if index % 5 == 0 else 0]
        runs.append(
            {
                "id": run_id,
                "organization_id": TEST_ORGANIZATION_ID,
                "partner_id": partner_id,
                "status": "incomplete" if "ERROR" in pattern else "complete",
                "sources": SOURCES,
                "started_by": f"user-{index % 4}",
                "started_by_name": f"User {index % 4}",
                "started_at": started,
                "finished_at": started + timedelta(seconds=5),
            }
        )
        results.extend(
            {
                "id": uuid.uuid4(),
                "partner_id": partner_id,
                "run_id": run_id,
                "source": source,
                "status": status,
                "checked_at": started,
                "raw_response": {},
            }
            for source, status in zip(SOURCES, pattern, strict=True)
        )
    db.execute(insert(CheckRun), runs)
    db.execute(insert(CheckResult), results)
    # Fresh statistics, as the database has after a while in real use.
    db.execute(text("ANALYZE partners, check_runs, check_results"))
    return partner_ids


@slow
def test_every_filter_answers_within_two_seconds(
    client: TestClient, db: Session
) -> None:
    partner_ids = fill(db)
    middle = START + timedelta(minutes=30 * RUNS // 2)
    cases = {
        "no filter": {},
        "last page": {"page": RUNS // 20},
        "partner history": {"partner_id": str(partner_ids[42])},
        "partner name": {"partner": "0042 bau"},
        "identifier": {"identifier": "atu 1000004"},
        "date range": {
            "date_from": middle.isoformat(),
            "date_to": (middle + timedelta(days=30)).isoformat(),
        },
        "overall RED": {"overall": "RED"},
        "overall YELLOW": {"overall": "YELLOW"},
        "user": {"started_by": "user-2"},
        "all together": {
            "partner": "bau",
            "date_from": START.isoformat(),
            "overall": "GREEN",
            "started_by": "user-1",
        },
    }
    client.get("/api/v1/history")  # warm up (first query plans, token keys)

    timings = {}
    for name, params in cases.items():
        started = time.perf_counter()
        response = client.get("/api/v1/history", params=params)
        timings[name] = time.perf_counter() - started
        assert response.status_code == 200, response.text
        assert response.json()["items"], name
    started = time.perf_counter()
    assert client.get("/api/v1/history/users").status_code == 200
    timings["users"] = time.perf_counter() - started

    for name, seconds in timings.items():
        print(f"{name:>16}: {seconds * 1000:6.0f} ms")
    assert client.get("/api/v1/history").json()["total"] == RUNS
    slow_ones = {n: s for n, s in timings.items() if s >= LIMIT_SECONDS}
    assert not slow_ones, f"slower than {LIMIT_SECONDS} s: {slow_ones}"
