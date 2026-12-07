import os
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import delete, inspect, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.adapters.base import CheckSubject, Scenario
from app.adapters.firmenbuch import FirmenbuchAdapter, get_firmenbuch_adapter
from app.adapters.gisa import GisaAdapter, get_gisa_adapter
from app.adapters.hfu import HfuAdapter, get_hfu_adapter
from app.adapters.vies import ViesAdapter, get_vies_adapter
from app.auth import TokenVerifier, get_token_verifier
from app.checks.executor import get_session_factory
from app.checks.queue import get_run_dispatcher, run_in_background
from app.db.models import (
    ApiIdempotencyKey,
    ApiToken,
    BmfImport,
    BmfListEntry,
    CheckNote,
    CheckResult,
    CheckRun,
    EvidenceRecord,
    Organization,
    Partner,
    SecurityEvent,
)
from app.db.session import engine, get_db

# No background copying of Keycloak events while testing (app/security/background.py).
os.environ["SECURITY_EVENTS_SYNC_SECONDS"] = "0"
# No background import of the BMF list while testing (app/bmf/background.py).
os.environ["BMF_IMPORT_INTERVAL_SECONDS"] = "0"
# No background retention job while testing (app/organization/data.py).
os.environ["RETENTION_INTERVAL_SECONDS"] = "0"
os.environ.pop("EVIDENCE_RETENTION_YEARS", None)
# Tests do not close interrupted check runs in the real database at startup.
os.environ["CHECK_RUN_STARTUP_CLEANUP"] = "0"
# Check runs ask the Firmenbuch only when it is set up; tests that need it say so.
os.environ.pop("FIRMENBUCH_API_KEY", None)
os.environ.pop("FIRMENBUCH_ADAPTER", None)
os.environ.pop("GISA_API_KEY", None)
os.environ.pop("GISA_ADAPTER", None)

from app.main import app
from app.security.keycloak import get_keycloak_client

VALID_ANSWER = {
    "isValid": True,
    "requestDate": "2026-10-31T13:46:27.800Z",
    "userError": "VALID",
    "name": "Muster Bau GmbH",
    "address": "Hauptstrasse 1\nAT-1010 Wien",
    "vatNumber": "U12345678",
}


class FakeVies(ViesAdapter):
    """Stands in for VIES in API tests: no internet, answer chosen by the test.

    Only the call to VIES is replaced; reading and explaining the answer is the real
    adapter code.
    """

    def __init__(self) -> None:
        super().__init__(sleep=lambda _seconds: None)
        self.answer: dict[str, Any] = VALID_ANSWER
        self.checked: list[str] = []
        # The organisation's own VAT number sent with each call (None: none set).
        self.requesters: list[str | None] = []

    def query(self, subject: CheckSubject, timeout: float) -> dict[str, Any]:
        self.checked.append(subject.vat_number)
        self.requesters.append(subject.requester_vat)
        return self.answer


# A parsed HFU answer (app/adapters/hfu.py): the partner is on the list as employer.
HFU_LISTED_ANSWER = {
    "stichtag": "2026-11-16",
    "requester": {"uidAuftraggeber": "ATU99999999"},
    "checked": {"uidAuftragnehmer": "ATU12345678"},
    "auftragnehmerRS": [
        {
            "dgnrAuftragnehmer": "999999999",
            "vsnrAuftragnehmer": None,
            "auftragnehmerName": "Muster Bau GmbH",
            "auftragnehmerHauptanschrift": "3100 St. Pölten, Rathausplatz 6",
            "firmenbuchnummer": "123456d",
            "uid": "ATU12345678",
            "hfuListeDgJN": "J",
            "hfuListeEpuJN": "N",
            "hinweis": None,
            "einzelunternehmen": [],
        }
    ],
}


class FakeHfu(HfuAdapter):
    """Stands in for the ÖGK HFU service in API tests: answer chosen by the test."""

    def __init__(self) -> None:
        super().__init__(sleep=lambda _seconds: None)
        self.answer: dict[str, Any] = HFU_LISTED_ANSWER
        self.checked: list[str | None] = []
        self.requesters: list[str | None] = []

    def query(self, subject: CheckSubject, timeout: float) -> dict[str, Any]:
        self.checked.append(subject.vat_number)
        self.requesters.append(subject.requester_vat)
        if not subject.requester_vat:
            # The real adapter answers without a request in this case.
            return super().query(subject, timeout)
        return self.answer


class FakeFirmenbuch(FirmenbuchAdapter):
    """Stands in for the Firmenbuch in API tests: answer chosen by the test.

    The answer starts as the adapter's own sample of a registered, active company.
    """

    def __init__(self) -> None:
        super().__init__(api_key="test-key", sleep=lambda _seconds: None)
        self.answer: dict[str, Any] = self.sample_answer(
            Scenario.OK, CheckSubject(vat_number=None, register_number="123456a")
        )
        self.checked: list[str | None] = []

    def query(self, subject: CheckSubject, timeout: float) -> dict[str, Any]:
        self.checked.append(subject.register_number)
        return self.answer


class FakeGisa(GisaAdapter):
    """Stands in for GISA in API tests: answer chosen by the test.

    The answer starts as the adapter's own sample: one active licence, one suspended.
    """

    def __init__(self) -> None:
        super().__init__(api_key="test-key", sleep=lambda _seconds: None)
        self.answer: dict[str, Any] = self.sample_answer(
            Scenario.OK, CheckSubject(vat_number=None, register_number="123456a")
        )
        self.checked: list[str | None] = []

    def query(self, subject: CheckSubject, timeout: float) -> dict[str, Any]:
        self.checked.append(subject.register_number)
        return self.answer


TEST_ISSUER = "http://keycloak.test/realms/bizpartnercheck"
TEST_AUDIENCE = "bizpartnercheck-api"
TEST_KEY_ID = "test-key"


class TokenFactory:
    """Signs access tokens like Keycloak does, with a key that exists only in the tests.

    The API checks them with the real TokenVerifier, so tests go through the same
    code as production; only the public key comes from here instead of Keycloak.
    """

    def __init__(self) -> None:
        self.private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048
        )

    def make(
        self,
        *,
        sub: str = "user-1",
        email: str | None = "anna@example.com",
        name: str | None = "Anna Muster",
        expires_in: int = 300,
        issuer: str = TEST_ISSUER,
        audience: str | list[str] = TEST_AUDIENCE,
        typ: str = "Bearer",
        key: Any = None,
        kid: str = TEST_KEY_ID,
        algorithm: str = "RS256",
        omit: tuple[str, ...] = (),
        extra: dict[str, Any] | None = None,
    ) -> str:
        now = int(time.time())
        claims: dict[str, Any] = {
            "iss": issuer,
            "aud": audience,
            "sub": sub,
            "typ": typ,
            "iat": now,
            "exp": now + expires_in,
            "email": email,
            "name": name,
            "organization_id": "00000000-0000-0000-0000-000000000001",
            "realm_access": {"roles": ["checker"]},
        }
        claims.update(extra or {})
        for claim in omit:
            claims.pop(claim, None)
        return jwt.encode(
            claims, key or self.private_key, algorithm=algorithm, headers={"kid": kid}
        )

    def verifier(self) -> TokenVerifier:
        public_key = self.private_key.public_key()

        def resolve(token: str) -> Any:
            if jwt.get_unverified_header(token).get("kid") != TEST_KEY_ID:
                raise jwt.PyJWKClientError("Unable to find a signing key")
            return public_key

        return TokenVerifier(TEST_ISSUER, TEST_AUDIENCE, resolve)


@pytest.fixture(scope="session")
def tokens() -> TokenFactory:
    return TokenFactory()


@pytest.fixture(scope="session")
def database_ready() -> None:
    """Stop with a clear hint instead of long errors when the database is not ready."""
    try:
        tables = inspect(engine).get_table_names()
    except OperationalError:
        pytest.exit(
            "The database is not reachable. Start it with "
            "`docker compose -f infra/docker-compose.yml up -d`.",
            returncode=1,
        )
    needed = {
        "partners",
        "check_results",
        "check_runs",
        "evidence_records",
        "security_events",
        "bmf_list_entries",
    }
    if not needed <= set(tables):
        pytest.exit(
            "The database tables are missing. Run `uv run alembic upgrade head` in `backend`.",
            returncode=1,
        )


@pytest.fixture
def db(database_ready: None) -> Iterator[Session]:
    """A session inside a transaction that is rolled back after the test.

    Tests use the real database (tables from `alembic upgrade head`),
    but leave no data behind. Each test starts without partners, checks and
    security log entries, and without an organisation VAT number;
    your own data comes back when the transaction is rolled back.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    # Evidence records are append-only too; this transaction may empty them (rolled back).
    session.execute(text("SET LOCAL bizpartnercheck.allow_evidence_delete = 'on'"))
    session.execute(delete(EvidenceRecord))
    session.execute(text("SET LOCAL bizpartnercheck.allow_evidence_delete = 'off'"))
    session.execute(delete(ApiIdempotencyKey))
    session.execute(delete(CheckNote))
    session.execute(delete(CheckResult))
    session.execute(delete(CheckRun))
    session.execute(delete(Partner))
    # API tokens you created by hand must not change test results (SCRUM-57).
    session.execute(delete(ApiToken))
    session.execute(delete(BmfListEntry))
    session.execute(delete(BmfImport))
    # A VAT number set by hand in the local database must not change test results.
    session.execute(update(Organization).values(vat_number=None))
    # The security log is append-only; this transaction may empty it (it is rolled back).
    session.execute(
        text("SET LOCAL bizpartnercheck.allow_security_event_delete = 'on'")
    )
    session.execute(delete(SecurityEvent))
    session.execute(
        text("SET LOCAL bizpartnercheck.allow_security_event_delete = 'off'")
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def fake_vies() -> FakeVies:
    return FakeVies()


@pytest.fixture
def fake_hfu() -> FakeHfu:
    return FakeHfu()


@pytest.fixture
def fake_firmenbuch() -> FakeFirmenbuch:
    return FakeFirmenbuch()


@pytest.fixture
def fake_gisa() -> FakeGisa:
    return FakeGisa()


@pytest.fixture
def anonymous_client(
    db: Session,
    fake_vies: FakeVies,
    fake_hfu: FakeHfu,
    fake_firmenbuch: FakeFirmenbuch,
    fake_gisa: FakeGisa,
    tokens: TokenFactory,
) -> Iterator[TestClient]:
    """A client without sign-in token."""
    app.dependency_overrides[get_db] = lambda: db
    # Check runs go on after the response; in tests they use the same session. The
    # sources run in threads and store their answers one by one, so the shared test
    # session is used by one thread at a time.
    lock = threading.RLock()

    @contextmanager
    def one_at_a_time() -> Iterator[Session]:
        with lock:
            yield db

    app.dependency_overrides[get_session_factory] = lambda: one_at_a_time
    # No Redis in tests: runs are executed by the API itself, right after the response.
    app.dependency_overrides[get_run_dispatcher] = lambda: run_in_background
    # Tests never call the real VIES, ÖGK service, Firmenbuch, GISA or Keycloak.
    app.dependency_overrides[get_vies_adapter] = lambda: fake_vies
    app.dependency_overrides[get_hfu_adapter] = lambda: fake_hfu
    app.dependency_overrides[get_firmenbuch_adapter] = lambda: fake_firmenbuch
    app.dependency_overrides[get_gisa_adapter] = lambda: fake_gisa
    app.dependency_overrides[get_token_verifier] = tokens.verifier
    app.dependency_overrides[get_keycloak_client] = lambda: None
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def client(anonymous_client: TestClient, tokens: TokenFactory) -> TestClient:
    """A client of a signed-in user (valid token on every request)."""
    anonymous_client.headers["Authorization"] = f"Bearer {tokens.make()}"
    return anonymous_client


@pytest.fixture
def admin_token(tokens: TokenFactory) -> str:
    """Token of an organisation admin (realm role "org-admin")."""
    return tokens.make(
        sub="admin-1",
        email="admin@example.com",
        name="Anna Admin",
        extra={
            "realm_access": {"roles": ["org-admin", "default-roles-bizpartnercheck"]}
        },
    )
