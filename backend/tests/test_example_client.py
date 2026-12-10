"""The example client (SCRUM-217, T7.3.3) against the real API, with an API token.

Only the network is replaced: Keycloak's token URL answers with a test token, and
API requests go to the app through the TestClient. Everything else is the code an
ERP developer copies: backend/examples/check_client.py.
"""

import importlib.util
import json
import pathlib
import sys
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import ApiToken
from app.tenancy import TEST_ORGANIZATION_ID
from tests.test_api_tokens import api_token_header

TOKEN_URL = (
    "https://auth.example.test/realms/bizpartnercheck/protocol/openid-connect/token"
)
BASE_URL = "https://bizpartnercheck.example.test"
PATH = pathlib.Path(__file__).resolve().parents[1] / "examples" / "check_client.py"


def load_client():
    spec = importlib.util.spec_from_file_location("check_client", PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_client"] = module
    spec.loader.exec_module(module)
    return module


check_client = load_client()


@pytest.fixture
def api_token(db: Session) -> ApiToken:
    token_id = uuid.uuid4()
    token = ApiToken(
        id=token_id,
        organization_id=TEST_ORGANIZATION_ID,
        name="SAP",
        scope="checker",
        client_id=f"api-token-{token_id}",
        keycloak_client_uuid="kc-1",
        created_by_id="admin-1",
        created_by_name="Anna Admin",
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    db.add(token)
    db.commit()
    return token


class Network:
    """Keycloak and the API, as the client sees them."""

    def __init__(self, api: TestClient, tokens, api_token: ApiToken) -> None:
        self.api = api
        self.tokens = tokens
        self.api_token = api_token
        self.calls: list[tuple[str, str]] = []
        self.secret = "s3cret"

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url))
        if url == TOKEN_URL:
            form = dict(pair.split("=") for pair in body.decode().split("&"))
            if form.get("client_secret") != self.secret:
                return check_client.Answer(401, {}, b'{"error": "unauthorized_client"}')
            bearer = api_token_header(self.tokens, str(self.api_token.id))
            token = bearer["Authorization"].removeprefix("Bearer ")
            answer = {"access_token": token, "expires_in": 300}
            return check_client.Answer(200, {}, json.dumps(answer).encode())
        assert url.startswith(BASE_URL), url
        response = self.api.request(
            method, url.removeprefix(BASE_URL), headers=headers, content=body
        )
        return check_client.Answer(
            response.status_code, dict(response.headers), response.content
        )


@pytest.fixture
def network(anonymous_client: TestClient, tokens, api_token: ApiToken) -> Network:
    return Network(anonymous_client, tokens, api_token)


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BPC_BASE_URL", BASE_URL)
    monkeypatch.setenv("BPC_TOKEN_URL", TOKEN_URL)
    monkeypatch.setenv("BPC_CLIENT_ID", "api-token-x")
    monkeypatch.setenv("BPC_CLIENT_SECRET", "s3cret")
    monkeypatch.setattr(check_client.time, "sleep", lambda _seconds: None)


def test_client_checks_a_partner_and_saves_the_report(
    network: Network, settings: None, tmp_path, capsys
) -> None:
    pdf = tmp_path / "report.pdf"

    code = check_client.main(
        [
            "--vat",
            "ATU12345678",
            "--name",
            "Muster Bau GmbH",
            "--idempotency-key",
            "erp-order-4711",
            "--pdf",
            str(pdf),
        ],
        transport=network,
    )

    output = capsys.readouterr().out
    assert code == 0, output
    assert "Started check" in output
    assert "VIES" in output and "Overall:" in output
    assert pdf.read_bytes().startswith(b"%PDF")
    # One access token for all requests.
    assert [url for _, url in network.calls].count(TOKEN_URL) == 1


def test_same_idempotency_key_gives_the_same_check(
    network: Network, settings: None
) -> None:
    client = check_client.Client(BASE_URL, TOKEN_URL, "api-token-x", "s3cret", network)
    partner = {"vat_number": "ATU12345678"}

    first = client.wait_for(client.start_check(partner, "erp-order-4711"))
    again = client.start_check(partner, "erp-order-4711")

    assert again["check_id"] == first["check_id"]
    assert again["status"] in ("complete", "incomplete")


def test_api_errors_are_reported_with_their_code(
    network: Network, settings: None, capsys
) -> None:
    code = check_client.main(["--vat", "ATU1"], transport=network)

    assert code == 1
    assert "422 invalid_vat_format" in capsys.readouterr().err


def test_wrong_secret_is_reported(network: Network, settings: None, capsys) -> None:
    network.secret = "another"

    code = check_client.main(["--vat", "ATU12345678"], transport=network)

    assert code == 1
    assert "token_refused" in capsys.readouterr().err


def test_missing_settings_are_named(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    for name in ("BPC_TOKEN_URL", "BPC_CLIENT_ID", "BPC_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)

    assert check_client.main(["--vat", "ATU12345678"]) == 2
    assert "BPC_CLIENT_SECRET" in capsys.readouterr().err


def test_rate_limit_waits_as_long_as_retry_after_says() -> None:
    waits: list[float] = []
    answers = iter(
        [
            check_client.Answer(200, {}, b'{"access_token": "t", "expires_in": 300}'),
            check_client.Answer(
                429,
                {"Retry-After": "7"},
                b'{"detail": {"code": "rate_limited", "message": "Wait."}}',
            ),
            check_client.Answer(200, {}, b'{"id": "me"}'),
        ]
    )
    client = check_client.Client(
        BASE_URL,
        TOKEN_URL,
        "id",
        "secret",
        transport=lambda *_: next(answers),
        sleep=waits.append,
    )

    assert client.request("GET", "/api/v1/me").json() == {"id": "me"}
    assert waits == [7.0]


def test_a_check_that_does_not_finish_times_out() -> None:
    running = {
        "check_id": "c1",
        "status": "running",
        "links": {"self": "/api/v1/checks/c1"},
    }
    token = check_client.Answer(200, {}, b'{"access_token": "t", "expires_in": 300}')
    still_running = check_client.Answer(200, {}, json.dumps(running).encode())
    client = check_client.Client(
        BASE_URL,
        TOKEN_URL,
        "id",
        "secret",
        transport=lambda method, url, *_: token if url == TOKEN_URL else still_running,
        sleep=lambda _seconds: None,
    )

    with pytest.raises(TimeoutError):
        client.wait_for(running)
