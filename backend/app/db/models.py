import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Organization(Base):
    __tablename__ = "organizations"
    __table_args__ = (UniqueConstraint("vat_number", name="uq_organizations_vat"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    vat_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Partner(Base):
    __tablename__ = "partners"
    __table_args__ = (
        # The same VAT number may exist only once per organization (tenant).
        UniqueConstraint(
            "organization_id", "vat_number", name="uq_partners_organization_vat"
        ),
        # The same company register number, too. Several partners without one are fine
        # (NULLs are never equal in a unique constraint).
        UniqueConstraint(
            "organization_id",
            "company_register_number",
            name="uq_partners_organization_register",
        ),
        # A partner needs at least one identifier.
        CheckConstraint(
            "vat_number IS NOT NULL OR company_register_number IS NOT NULL",
            name="ck_partners_identifier",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    # Stored normalised: upper case, no spaces, e.g. "ATU12345678". Empty if the partner
    # was added by company register number only.
    vat_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # Austrian company register number (Firmenbuchnummer), stored normalised: digits
    # without leading zeros + lower-case letter, e.g. "123456a" (app/partners/register.py).
    company_register_number: Mapped[str | None] = mapped_column(
        String(10), nullable=True
    )
    # Optional company name, editable by the user.
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Archived partners remain in the database with their check history.
    is_archived: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # Updated automatically when the partner record changes.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class CheckRun(Base):
    """One click on "Check": all sources asked for one partner (S5.1).

    The run starts as "running"; when every source has answered (or the time limit is
    over) it becomes "complete" (every source gave a result) or "incomplete" (at least
    one source failed or did not answer). Its results are the check_results rows with
    this run_id; the run and its results are stored in one transaction.
    """

    __tablename__ = "check_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('running', 'complete', 'incomplete')",
            name="ck_check_runs_status",
        ),
        # History of a partner and of an organisation, newest first.
        Index("ix_check_runs_partner_started_at", "partner_id", "started_at"),
        Index("ix_check_runs_organization_started_at", "organization_id", "started_at"),
        # History filtered by user (S6.2).
        Index("ix_check_runs_organization_started_by", "organization_id", "started_by"),
        # Finding runs left "running" after a crash (T5.1.5).
        Index("ix_check_runs_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False
    )
    partner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("partners.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    # The sources this run asks, e.g. ["VIES", "BMF", "HFU"]; the progress screen
    # shows "waiting" for each of them until its result is stored.
    sources: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    # Who started the run: the Keycloak user ID ("sub"), later also API tokens.
    started_by: Mapped[str | None] = mapped_column(String(64))
    # Name and e-mail from the token at the start. The evidence record is written when the
    # run finishes (often by the worker, without a token), so they are kept here.
    started_by_name: Mapped[str | None] = mapped_column(String(255))
    started_by_email: Mapped[str | None] = mapped_column(String(320))
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Trades the job needs, chosen when starting (S4.7), e.g. ["baumeister"]; compared
    # with the GISA licences when the run is read (app/checks/licences.py). NULL: none.
    required_trades: Mapped[list[str] | None] = mapped_column(JSONB)
    # Financial risk indicator (S8.2, app/financials/indicator.py), stored when the run
    # finishes with the figures and thresholds it was made with. NULL: no financial
    # source is set up (FINANCIALS_SOURCE), or the run is older.
    financial_indicator: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class CheckResult(Base):
    """One check of a partner against one source (e.g. VIES, BMF).

    A new row is added for every check; old rows are never changed, so the history
    shows what a source said at which time. The columns follow the common result of
    all source adapters (app/adapters/base.py, docs/source-adapters.md).
    """

    __tablename__ = "check_results"
    __table_args__ = (
        CheckConstraint(
            "status IN ('OK', 'FINDING', 'REVIEW', 'NOT_APPLICABLE', 'ERROR')",
            name="ck_check_results_status",
        ),
        # Fast lookup of the latest result per partner.
        Index("ix_check_results_partner_checked_at", "partner_id", "checked_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    partner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("partners.id"), nullable=False
    )
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    # Set by the app (not now() in the database), so two checks in one
    # transaction still get different times.
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    # The answer of the source exactly as received (or what went wrong).
    raw_response: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    # The sentence shown to people at the time of the check (empty for checks made
    # before it was stored; those are explained from raw_response).
    explanation: Mapped[str | None] = mapped_column(Text)
    # How current the source's data was (imported lists such as BMF); empty for
    # live sources, whose data is as of checked_at.
    data_as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The run this result belongs to; empty for single-source checks made before
    # check runs existed (and for the old /checks/<source> endpoints).
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("check_runs.id"), nullable=True, index=True
    )


class EvidenceRecord(Base):
    """Tamper-proof record of a finished check run, with its SHA-256 hash (S6.1).

    Append-only: a database trigger refuses UPDATE and DELETE. See docs/evidence-records.md.
    """

    __tablename__ = "evidence_records"
    __table_args__ = (
        UniqueConstraint("run_id", name="uq_evidence_records_run"),
        Index(
            "ix_evidence_records_organization_time", "organization_id", "recorded_at"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("check_runs.id"), nullable=False
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Canonical JSON. Text and not JSONB, because the hash is over the exact characters.
    content: Mapped[str] = mapped_column(Text, nullable=False)
    hash_algorithm: Mapped[str] = mapped_column(
        String(20), nullable=False, default="sha256"
    )
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class ApiToken(Base):
    """An API token for ERP or accounting software (SCRUM-57).

    The token itself is a Keycloak client (client credentials) bound to the
    organisation. This row keeps what the API needs to accept or refuse it on every
    request: a revoked or expired token is refused at once, even if Keycloak issued an
    access token for it a moment earlier. The client secret is never stored here.
    See docs/api-tokens.md.
    """

    __tablename__ = "api_tokens"
    __table_args__ = (
        UniqueConstraint("client_id", name="uq_api_tokens_client_id"),
        CheckConstraint("scope IN ('checker', 'reviewer')", name="ck_api_tokens_scope"),
        Index("ix_api_tokens_organization", "organization_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # "checker": start checks and read results; "reviewer": read only.
    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    # The Keycloak client: clientId (what the software sends) and Keycloak's internal ID.
    client_id: Mapped[str] = mapped_column(String(100), nullable=False)
    keycloak_client_uuid: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by_name: Mapped[str | None] = mapped_column(String(255))
    created_by_email: Mapped[str | None] = mapped_column(String(320))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_by_id: Mapped[str | None] = mapped_column(String(64))
    revoked_by_email: Mapped[str | None] = mapped_column(String(320))


class ApiIdempotencyKey(Base):
    """An Idempotency-Key the Check API has seen (SCRUM-54).

    The same key of an organisation always gives the same check run; a key reused for
    a different request is refused. See docs/check-api.md.
    """

    __tablename__ = "api_idempotency_keys"
    __table_args__ = (
        UniqueConstraint("organization_id", "key", name="uq_api_idempotency_keys_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False
    )
    key: Mapped[str] = mapped_column(String(255), nullable=False)
    # SHA-256 of the request body, to notice a key reused for another request.
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("check_runs.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CheckNote(Base):
    """A note or decision on a finished check run (S6.4).

    Kept apart from the evidence record: adding a note never changes the record or its
    hash. Notes are only added, never changed or deleted (the API has no edit or delete).
    """

    __tablename__ = "check_notes"
    __table_args__ = (
        CheckConstraint(
            "decision IS NULL OR decision IN ('APPROVED', 'REJECTED', 'ON_HOLD')",
            name="ck_check_notes_decision",
        ),
        Index("ix_check_notes_run_created_at", "run_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("check_runs.id"), nullable=False
    )
    # APPROVED, REJECTED, ON_HOLD, or empty for a plain note.
    decision: Mapped[str | None] = mapped_column(String(20))
    text: Mapped[str | None] = mapped_column(Text)
    # From the token when the note is written: "user" or "api_token".
    author_type: Mapped[str] = mapped_column(String(20), nullable=False, default="user")
    author_id: Mapped[str] = mapped_column(String(64), nullable=False)
    author_name: Mapped[str | None] = mapped_column(String(255))
    author_email: Mapped[str | None] = mapped_column(String(320))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class ApiTokenUsage(Base):
    """Requests of an API token per minute, for the request limit (SCRUM-54)."""

    __tablename__ = "api_token_usage"

    token_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("api_tokens.id", ondelete="CASCADE"), primary_key=True
    )
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True
    )
    count: Mapped[int] = mapped_column(nullable=False, default=0)


class SecurityEvent(Base):
    """Security log: sign-ins, failed sign-ins, user and role changes, tokens, exports.

    Append-only: a database trigger refuses UPDATE, and DELETE unless a deletion was
    explicitly allowed (retention, removing an organisation). See docs/security-log.md.
    """

    __tablename__ = "security_events"
    __table_args__ = (
        Index(
            "ix_security_events_organization_time",
            "organization_id",
            "occurred_at",
            "id",
        ),
        # Events copied from Keycloak are stored only once, however often we sync.
        Index(
            "uq_security_events_source_external_id",
            "source",
            "external_id",
            unique=True,
            postgresql_where="external_id IS NOT NULL",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Empty for events that belong to no customer (e.g. a failed sign-in with an unknown e-mail).
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id"), nullable=True
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # Who did it (Keycloak user ID and e-mail), and whom it concerns (e.g. the changed user).
    actor_id: Mapped[str | None] = mapped_column(String(64))
    actor_email: Mapped[str | None] = mapped_column(String(320))
    subject_id: Mapped[str | None] = mapped_column(String(64))
    subject_email: Mapped[str | None] = mapped_column(String(320))
    ip_address: Mapped[str | None] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # "keycloak" or "app"
    external_id: Mapped[str | None] = mapped_column(String(80))
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class BmfListEntry(Base):
    """One entry of the BMF list of fake companies (Scheinunternehmen, § 8 SBBG).

    The list is copied from the BMF feed by app/bmf/importer.py. Entries are never
    deleted: when an entry is no longer in the feed, removed_at is set, so older check
    results can still show what the list said. Details: docs/bmf.md
    """

    __tablename__ = "bmf_list_entries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Fingerprint of the entry's content; the same entry in the next import has the same key.
    entry_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    # For name matching: lower case, no legal form, no punctuation (app/bmf/names.py).
    normalized_name: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    address: Mapped[str | None] = mapped_column(Text)
    # Normalised like partners.vat_number, e.g. "ATU12345678".
    vat_number: Mapped[str | None] = mapped_column(String(20), index=True)
    # Kennziffer des Unternehmensregisters (usually the same as the UID).
    ur_number: Mapped[str | None] = mapped_column(String(20), index=True)
    # Firmenbuch number, normalised without spaces, e.g. "342859f".
    register_number: Mapped[str | None] = mapped_column(String(20), index=True)
    # Only for individuals (sole traders).
    birth_date: Mapped[date | None] = mapped_column(Date)
    published_on: Mapped[date] = mapped_column(Date, nullable=False)
    # "Zeitpunkt als Scheinunternehmen" and "Rechtskraft Bescheid".
    fake_since: Mapped[date | None] = mapped_column(Date)
    decision_final_on: Mapped[date | None] = mapped_column(Date)
    link: Mapped[str | None] = mapped_column(Text)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Set when the entry is no longer in the feed; such entries are not matched.
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BmfImport(Base):
    """One run of the BMF list import (history; the last success decides the data age)."""

    __tablename__ = "bmf_imports"
    __table_args__ = (
        CheckConstraint(
            "status IN ('SUCCESS', 'FAILED')", name="ck_bmf_imports_status"
        ),
        Index("ix_bmf_imports_status_finished_at", "status", "finished_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    finished_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(String(10), nullable=False)
    # "schedule" or "manual" (with the e-mail of the admin who started it).
    trigger: Mapped[str] = mapped_column(String(20), nullable=False)
    started_by: Mapped[str | None] = mapped_column(String(320))
    entries_in_feed: Mapped[int | None] = mapped_column()
    entries_added: Mapped[int | None] = mapped_column()
    entries_removed: Mapped[int | None] = mapped_column()
    error: Mapped[str | None] = mapped_column(Text)
