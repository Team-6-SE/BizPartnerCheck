"""The demo seed script (SCRUM-254) against the real API, with an API token.

Uses the same fake network as the example client test: only Keycloak and the HTTP
connection are replaced, the requests go to the app through the TestClient.
"""

import importlib.util
import pathlib
import sys

import pytest

from tests import test_example_client as example
from tests.test_api_tokens import api_token_header
from tests.test_example_client import Network

# The fixtures of the example client test: API token, fake network, settings.
api_token = example.api_token
network = example.network
settings = example.settings

PATH = pathlib.Path(__file__).resolve().parents[1] / "examples" / "seed_demo.py"


def load_seed():
    spec = importlib.util.spec_from_file_location("seed_demo", PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["seed_demo"] = module
    spec.loader.exec_module(module)
    return module


seed_demo = load_seed()


@pytest.fixture
def fake_financials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FINANCIALS_SOURCE", "fake")


def test_demo_numbers_are_valid() -> None:
    from app.partners.register import validate_register_number
    from app.partners.vat import validate_vat_number

    for partner in seed_demo.DEMO_PARTNERS:
        if partner.vat_number:
            assert validate_vat_number(partner.vat_number) == partner.vat_number
        if partner.company_register_number:
            validate_register_number(partner.company_register_number)


def test_seed_adds_partners_checks_and_notes(
    network: Network, settings: None, fake_financials: None, capsys
) -> None:
    code = seed_demo.main([], transport=network)

    output = capsys.readouterr().out
    assert code == 0, output
    assert output.count("check ") == len(seed_demo.DEMO_PARTNERS)
    assert "note: APPROVED" in output and "note: ON_HOLD" in output

    partners = network.api.get("/api/v1/partners", headers=_bearer(network)).json()
    names = {p["company_name"] for p in _items(partners)}
    assert {p.name for p in seed_demo.DEMO_PARTNERS} <= names


def test_running_it_again_adds_nothing(
    network: Network, settings: None, fake_financials: None, capsys
) -> None:
    assert seed_demo.main([], transport=network) == 0
    capsys.readouterr()

    assert seed_demo.main([], transport=network) == 0

    output = capsys.readouterr().out
    assert "note: already there (1)" in output
    assert "note: APPROVED" not in output


def test_dry_run_sends_nothing(network: Network, capsys) -> None:
    assert seed_demo.main(["--dry-run"], transport=network) == 0

    assert network.calls == []
    assert "demo-seed-v1-1" in capsys.readouterr().out


def test_missing_settings_are_named(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    for name in ("BPC_TOKEN_URL", "BPC_CLIENT_ID", "BPC_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)

    assert seed_demo.main([]) == 2
    assert "BPC_CLIENT_SECRET" in capsys.readouterr().err


def _bearer(network: Network) -> dict[str, str]:
    return api_token_header(network.tokens, str(network.api_token.id))


def _items(page):
    return page["items"] if isinstance(page, dict) else page
