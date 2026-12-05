"""Check history (S6.2, T6.2.1): every check run of the organisation, with filters.

    GET /api/v1/history          the runs, newest first, in pages
    GET /api/v1/history/users    who started runs, for the "user" filter

The detail view of one run is GET /api/v1/runs/{run_id} (app/checks/router.py): it
shows the stored results, read-only. Like every query, the history only sees runs of
the organisation in the sign-in token.

The overall result (GREEN, YELLOW, RED) is not stored but computed from the stored
results with the current rules (docs/overall-result.md). To filter by it without
loading every run, the same rules are also written as SQL (overall_ranks); a test
checks that both always agree.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy import ColumnElement, Subquery, case, func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, aliased

from app.adapters.base import CheckStatus
from app.checks.overall import (
    SEVERITY,
    Level,
    Rules,
    overall_result,
    register_sources_apply,
    sources_left_out,
)
from app.checks.runs import RUNNING
from app.db.models import CheckResult, CheckRun, Partner
from app.db.session import get_db
from app.errors import api_error
from app.partners.register import normalize_register_number
from app.partners.vat import normalize_vat_number
from app.tenancy import get_current_organization_id

router = APIRouter(prefix="/history", tags=["history"])

DbSession = Annotated[Session, Depends(get_db)]
OrganizationId = Annotated[uuid.UUID, Depends(get_current_organization_id)]

LEVEL_OF_RANK = {rank: level for level, rank in SEVERITY.items()}
YELLOW_RANK = SEVERITY[Level.YELLOW]


class HistoryItem(BaseModel):
    """One check run in the history list."""

    id: uuid.UUID
    partner_id: uuid.UUID
    # The partner as it is now (the name can be edited; the numbers never change).
    company_name: str | None
    vat_number: str | None
    company_register_number: str | None
    partner_archived: bool
    # running, complete or incomplete.
    status: str
    sources: list[str]
    started_at: datetime
    finished_at: datetime | None
    # Keycloak user ID and the name (else e-mail) at the time of the run; null for
    # older runs.
    started_by: str | None
    started_by_name: str | None
    # GREEN, YELLOW or RED with a short explanation; null while the run is running.
    overall_level: Level | None
    overall_summary: str | None


class HistoryPage(BaseModel):
    items: list[HistoryItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class HistoryUser(BaseModel):
    """Someone who started runs in this organisation."""

    id: str
    # The name of their latest run; null if no name was stored.
    name: str | None


def overall_ranks(organization_id: uuid.UUID, rules: Rules | None = None) -> Subquery:
    """The overall level of each run as a number (SEVERITY), computed in SQL.

    The same rules as app/checks/overall.py: the worst source wins, a source without
    a result is YELLOW, and a run in which no source applied is YELLOW. NULL while the
    run is running. The results of the organisation's runs are grouped once (one hash
    aggregate), which stays cheap for many runs; the caller joins it with
    join_overall_ranks.
    """
    rules = rules or Rules.from_env()
    rank = case(
        *(
            (CheckResult.status == status_.value, SEVERITY[rules.level_of(status_)])
            for status_ in CheckStatus
        ),
        else_=YELLOW_RANK,
    )
    run = aliased(CheckRun, name="ranked_run")
    grouped = (
        select(
            CheckResult.run_id.label("run_id"),
            func.max(rank).label("worst"),
            func.bool_and(CheckResult.status == CheckStatus.NOT_APPLICABLE.value).label(
                "nothing_applied"
            ),
            func.count(CheckResult.source.distinct()).label("answered"),
        )
        .join(run, run.id == CheckResult.run_id)
        .where(
            run.organization_id == organization_id,
            # Only results of the run's own sources count.
            run.sources.has_key(CheckResult.source),
        )
        .group_by(CheckResult.run_id)
        .subquery("run_ranks")
    )
    return grouped


def overall_rank_of(ranks: Subquery) -> ColumnElement[int | None]:
    """The rank of CheckRun from the joined overall_ranks subquery."""
    missing = or_(
        ranks.c.answered.is_(None),
        ranks.c.answered < func.jsonb_array_length(CheckRun.sources),
    )
    return case(
        (CheckRun.status == RUNNING, None),
        # A source without a result: at least YELLOW.
        (
            missing,
            func.greatest(func.coalesce(ranks.c.worst, YELLOW_RANK), YELLOW_RANK),
        ),
        (ranks.c.nothing_applied, YELLOW_RANK),
        else_=ranks.c.worst,
    )


def _contains(value: str) -> str:
    """A LIKE pattern that finds `value` anywhere; % and _ are plain characters."""
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _as_utc(value: datetime | None) -> datetime | None:
    """A time without time zone is read as UTC."""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)


@router.get(
    "",
    response_model=HistoryPage,
    responses={422: {"description": "Invalid filter"}},
)
def list_history(
    db: DbSession,
    organization_id: OrganizationId,
    partner_id: uuid.UUID | None = Query(
        default=None, description="Only the runs of this partner (partner history)."
    ),
    partner: str | None = Query(
        default=None, max_length=255, description="Part of the company name."
    ),
    identifier: str | None = Query(
        default=None,
        max_length=50,
        description="Part of the VAT number or company register number.",
    ),
    date_from: datetime | None = Query(
        default=None, description="Runs started at or after this time."
    ),
    date_to: datetime | None = Query(
        default=None, description="Runs started before this time (not included)."
    ),
    overall: list[Level] | None = Query(
        default=None, description="Overall result; repeat for several."
    ),
    started_by: str | None = Query(
        default=None, max_length=64, description="Keycloak user ID of who started it."
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> HistoryPage:
    """The organisation's check runs, newest first, with filters.

    All filters can be combined. Runs of archived partners are included.
    """
    date_from, date_to = _as_utc(date_from), _as_utc(date_to)
    if date_from and date_to and date_from >= date_to:
        raise api_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "invalid_date_range",
            "The start of the date range must be before its end.",
            field="date_from",
        )

    query = (
        select(CheckRun, Partner)
        .join(Partner, Partner.id == CheckRun.partner_id)
        .where(CheckRun.organization_id == organization_id)
    )
    if partner_id is not None:
        query = query.where(CheckRun.partner_id == partner_id)
    if partner and partner.strip():
        query = query.where(
            Partner.company_name.ilike(_contains(partner.strip()), escape="\\")
        )
    if identifier and identifier.strip():
        query = query.where(_identifier_matches(identifier.strip()))
    if date_from is not None:
        query = query.where(CheckRun.started_at >= date_from)
    if date_to is not None:
        query = query.where(CheckRun.started_at < date_to)
    if started_by:
        query = query.where(CheckRun.started_by == started_by)
    if overall:
        ranks = {SEVERITY[level] for level in overall}
        run_ranks = overall_ranks(organization_id)
        query = query.outerjoin(run_ranks, run_ranks.c.run_id == CheckRun.id).where(
            overall_rank_of(run_ranks).in_(ranks)
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(CheckRun.started_at.desc(), CheckRun.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    statuses = _statuses(db, [run.id for run, _ in rows])
    return HistoryPage(
        items=[
            _item(run, partner_, statuses.get(run.id, {})) for run, partner_ in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/users", response_model=list[HistoryUser])
def list_history_users(
    db: DbSession, organization_id: OrganizationId
) -> list[HistoryUser]:
    """Everyone who started a run in this organisation, by name (for the user filter)."""
    # The name from the token, else the e-mail (runs store both since SCRUM-38).
    shown_name = func.coalesce(CheckRun.started_by_name, CheckRun.started_by_email)
    rows = db.execute(
        select(CheckRun.started_by, shown_name)
        .where(
            CheckRun.organization_id == organization_id,
            CheckRun.started_by.is_not(None),
        )
        # The latest name with a value, if there is one.
        .order_by(
            CheckRun.started_by,
            shown_name.is_(None),
            CheckRun.started_at.desc(),
        )
        .ext(distinct_on(CheckRun.started_by))
    ).all()
    users = [HistoryUser(id=user_id, name=name) for user_id, name in rows]
    return sorted(users, key=lambda u: ((u.name or "").casefold() or "￿", u.id))


def _identifier_matches(term: str) -> ColumnElement[bool]:
    """VAT or company register number contains the term, both normalised."""
    conditions: list[ColumnElement[bool]] = []
    vat_term = normalize_vat_number(term)
    if vat_term:
        conditions.append(Partner.vat_number.ilike(_contains(vat_term), escape="\\"))
    register_term = normalize_register_number(term)
    if register_term:
        conditions.append(
            Partner.company_register_number.ilike(_contains(register_term), escape="\\")
        )
    if not conditions:
        # Nothing left after normalising (e.g. only spaces or dashes): no match.
        return Partner.id.is_(None)
    return or_(*conditions)


def _statuses(db: Session, run_ids: list[uuid.UUID]) -> dict[uuid.UUID, dict[str, str]]:
    """The stored status per source of each run (one query for the whole page)."""
    statuses: dict[uuid.UUID, dict[str, str]] = {}
    if not run_ids:
        return statuses
    for run_id, source, status_ in db.execute(
        select(CheckResult.run_id, CheckResult.source, CheckResult.status).where(
            CheckResult.run_id.in_(run_ids)
        )
    ):
        statuses.setdefault(run_id, {})[source] = status_
    return statuses


def _item(run: CheckRun, partner: Partner, statuses: dict[str, str]) -> HistoryItem:
    level: Level | None = None
    summary: str | None = None
    if run.status != RUNNING:
        result = overall_result(
            run.sources,
            statuses,
            not_checked=sources_left_out(
                run.sources,
                register_sources_apply(
                    partner.vat_number, partner.company_register_number
                ),
            ),
        )
        level, summary = result.level, result.summary
    return HistoryItem(
        id=run.id,
        partner_id=run.partner_id,
        company_name=partner.company_name,
        vat_number=partner.vat_number,
        company_register_number=partner.company_register_number,
        partner_archived=partner.is_archived,
        status=run.status,
        sources=list(run.sources),
        started_at=run.started_at,
        finished_at=run.finished_at,
        started_by=run.started_by,
        started_by_name=run.started_by_name or run.started_by_email,
        overall_level=level,
        overall_summary=summary,
    )
