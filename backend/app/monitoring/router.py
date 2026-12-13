"""SCRUM-39: source-health overview for platform administrators.

Uses existing check_results and bmf_imports; no new database schema required.
No external service is contacted by this read-only endpoint.
"""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import PlatformAdmin
from app.bmf.importer import import_status
from app.db.models import CheckResult
from app.db.session import get_db

router = APIRouter(prefix="/admin/monitoring", tags=["platform administration"])
DbSession = Annotated[Session, Depends(get_db)]
SOURCE_NAMES = ("VIES", "BMF", "HFU", "FIRMENBUCH", "GISA")
STALE_AFTER = timedelta(hours=24)


class SourceHealth(BaseModel):
    source: str
    status: str  # healthy, degraded, stale, unknown
    last_success: datetime | None
    last_error: datetime | None
    last_checked: datetime | None
    data_age_hours: float | None
    consecutive_failures: int
    alert: bool


class MonitoringResponse(BaseModel):
    checked_at: datetime
    sources: list[SourceHealth]


def summarize_source(
    source: str,
    results: list[CheckResult],
    now: datetime,
    *,
    last_import_success: datetime | None = None,
    last_import_error: datetime | None = None,
    last_import_failed: bool = False,
) -> SourceHealth:
    """Keep a source with no observations UNKNOWN, never accidentally healthy."""
    results = sorted(results, key=lambda row: row.checked_at, reverse=True)
    last_checked = results[0].checked_at if results else None
    # A source that was not queried must not reset its failure count.
    results = [r for r in results if r.status != "NOT_APPLICABLE"]
    successful = next(
        (r.checked_at for r in results if r.status in {"OK", "FINDING", "REVIEW"}), None
    )
    errored = next((r.checked_at for r in results if r.status == "ERROR"), None)
    consecutive_failures = 0
    for result in results:
        if result.status != "ERROR":
            break
        consecutive_failures += 1
    if source == "BMF":
        successful = last_import_success
        errored = last_import_error
        consecutive_failures = max(consecutive_failures, int(last_import_failed))
    age = (now - successful).total_seconds() / 3600 if successful else None
    if source == "BMF" and (age is None or age > 24):
        status = "stale"
    elif successful is None and errored is None:
        status = "unknown"
    elif consecutive_failures >= 3 or (source == "BMF" and last_import_failed):
        status = "degraded"
    elif results and results[0].status == "ERROR" and source != "BMF":
        status = "degraded"
    else:
        status = "healthy"
    return SourceHealth(
        source=source,
        status=status,
        last_success=successful,
        last_error=errored,
        last_checked=last_checked,
        data_age_hours=round(max(0.0, age), 2) if age is not None else None,
        consecutive_failures=consecutive_failures,
        alert=status in {"stale", "degraded"},
    )


def load_source_health(db: Session) -> MonitoringResponse:
    now = datetime.now(UTC)
    # Read a bounded number of recent observations for each source.
    observations = {
        source: list(
            db.scalars(
                select(CheckResult)
                .where(CheckResult.source == source)
                .order_by(CheckResult.checked_at.desc())
                .limit(50)
            )
        )
        for source in SOURCE_NAMES
    }
    imported = import_status(db)
    success = imported.last_success.finished_at if imported.last_success else None
    attempt = imported.last_attempt
    failure = attempt is not None and attempt.status == "FAILED"
    sources = [
        summarize_source(
            source,
            observations[source],
            now,
            last_import_success=success if source == "BMF" else None,
            last_import_error=attempt.finished_at
            if source == "BMF" and failure
            else None,
            last_import_failed=failure if source == "BMF" else False,
        )
        for source in SOURCE_NAMES
    ]
    return MonitoringResponse(checked_at=now, sources=sources)


@router.get(
    "/sources",
    response_model=MonitoringResponse,
    summary="Get source monitoring status",
    description="Platform administrators can inspect recent source checks, failures, data freshness and monitoring alerts.",
)
def source_health(db: DbSession, _admin: PlatformAdmin) -> MonitoringResponse:
    return load_source_health(db)
