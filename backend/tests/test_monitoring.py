"""SCRUM-39: source status, permissions, and structured HTTP access logs."""

import json
import logging
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.bmf.importer import run_import
from app.monitoring.router import summarize_source
from pathlib import Path


def item(status: str, when: datetime):
    return SimpleNamespace(status=status, checked_at=when)


def test_source_without_checks_is_unknown():
    now = datetime.now(UTC)
    result = summarize_source("VIES", [], now)
    assert result.status == "unknown"
    assert not result.alert


def test_repeated_errors_raise_alert():
    now = datetime.now(UTC)
    records = [item("ERROR", now - timedelta(minutes=n)) for n in range(3)]
    result = summarize_source("HFU", records, now)
    assert result.status == "degraded"
    assert result.consecutive_failures == 3
    assert result.alert


def test_older_than_day_import_is_stale():
    now = datetime.now(UTC)
    result = summarize_source(
        "BMF", [], now, last_import_success=now - timedelta(hours=25)
    )
    assert result.status == "stale"
    assert result.data_age_hours == 25


def test_monitoring_requires_platform_role(anonymous_client: TestClient, tokens):
    endpoint = "/api/v1/admin/monitoring/sources"
    assert anonymous_client.get(endpoint).status_code == 401
    normal = {"Authorization": f"Bearer {tokens.make()}"}
    assert anonymous_client.get(endpoint, headers=normal).status_code == 403
    admin = {
        "Authorization": f"Bearer {tokens.make(extra={'realm_access': {'roles': ['platform-admin']}})}"
    }
    response = anonymous_client.get(endpoint, headers=admin)
    assert response.status_code == 200, response.text
    assert {row["source"] for row in response.json()["sources"]} == {
        "VIES",
        "BMF",
        "HFU",
        "FIRMENBUCH",
        "GISA",
    }


def test_recent_bmf_import_shows_healthy(
    anonymous_client: TestClient, tokens, db: Session
):
    feed = Path(__file__).parent / "fixtures" / "bmf_feed_sample.xml"
    run_import(db, feed.read_bytes(), trigger="manual")
    admin = {
        "Authorization": f"Bearer {tokens.make(extra={'realm_access': {'roles': ['platform-admin']}})}"
    }
    response = anonymous_client.get("/api/v1/admin/monitoring/sources", headers=admin)
    assert response.status_code == 200
    bmf = next(row for row in response.json()["sources"] if row["source"] == "BMF")
    assert bmf["status"] == "healthy"
    assert bmf["data_age_hours"] < 1


def test_logs_correlation_id_without_secrets(anonymous_client: TestClient, caplog):
    with caplog.at_level(logging.INFO, logger="bizpartnercheck.http"):
        response = anonymous_client.get(
            "/health",
            headers={
                "X-Correlation-ID": "scrum39-test",
                "Authorization": "Bearer secret-token-not-for-log",
            },
        )
    assert response.status_code == 200
    assert response.headers["x-correlation-id"] == "scrum39-test"
    events = [
        json.loads(row.message)
        for row in caplog.records
        if row.name == "bizpartnercheck.http"
    ]
    assert any(
        event["correlation_id"] == "scrum39-test" and event["status"] == 200
        for event in events
    )
    assert "secret-token-not-for-log" not in str(events)


def test_refused_requests_are_logged_too(anonymous_client: TestClient, caplog):
    # SCRUM-240: a request without a token (401) is exactly what the log should show.
    with caplog.at_level(logging.INFO, logger="bizpartnercheck.http"):
        response = anonymous_client.get(
            "/api/v1/partners", headers={"X-Correlation-ID": "refused-1"}
        )
    assert response.status_code == 401
    assert response.headers["x-correlation-id"] == "refused-1"
    events = [
        json.loads(row.message)
        for row in caplog.records
        if row.name == "bizpartnercheck.http"
    ]
    assert any(
        event["correlation_id"] == "refused-1" and event["status"] == 401
        for event in events
    )
