"""Servers never get the local demo users (SCRUM-240, infra/keycloak/strip_demo_users.py)."""

import json
import re
import runpy
from pathlib import Path

INFRA = Path(__file__).resolve().parents[2] / "infra"
REALM = INFRA / "keycloak" / "import" / "bizpartnercheck-realm.json"
script = runpy.run_path(str(INFRA / "keycloak" / "strip_demo_users.py"))


def test_demo_users_are_left_out_and_service_accounts_kept(tmp_path: Path) -> None:
    script["main"](REALM.parent, tmp_path)

    realm = json.loads((tmp_path / REALM.name).read_text(encoding="utf-8"))
    names = [u["username"] for u in realm["users"]]
    assert names == [
        "service-account-bizpartnercheck-api",
        "service-account-bizpartnercheck-registration",
    ]
    assert not any(u.get("credentials") for u in realm["users"])


def test_everything_else_of_the_realm_stays(tmp_path: Path) -> None:
    script["main"](REALM.parent, tmp_path)

    original = json.loads(REALM.read_text(encoding="utf-8"))
    stripped = json.loads((tmp_path / REALM.name).read_text(encoding="utf-8"))
    assert {k: v for k, v in stripped.items() if k != "users"} == {
        k: v for k, v in original.items() if k != "users"
    }
    # The ${...} placeholders (secrets, SMTP) are still there for Keycloak to fill in.
    assert stripped["smtpServer"]["host"].startswith("${SMTP_HOST")


def test_the_local_realm_still_has_its_demo_users() -> None:
    # Local development keeps them (README); only servers leave them out.
    realm = json.loads(REALM.read_text(encoding="utf-8"))
    assert {"demo@bizpartnercheck.local", "admin@bizpartnercheck.local"} <= {
        u["username"] for u in realm["users"]
    }


def test_the_server_imports_only_the_stripped_realm() -> None:
    compose = (INFRA / "compose.deploy.yml").read_text(encoding="utf-8")
    assert "./keycloak/import:/opt/keycloak/data/import" not in compose
    assert "keycloak_import:/opt/keycloak/data/import:ro" in compose
    assert "service_completed_successfully" in compose


# --- Business e-mail (SCRUM-238, docs/email-setup.md) ---------------------------

THEME = INFRA / "keycloak" / "themes" / "bizpartnercheck" / "email"


def _messages(language: str) -> dict[str, str]:
    lines = (THEME / "messages" / f"messages_{language}.properties").read_text(
        encoding="utf-8"
    )
    return dict(
        line.split("=", 1)
        for line in lines.splitlines()
        if line.strip() and not line.startswith("#")
    )


def test_keycloak_sends_with_the_server_mail_settings() -> None:
    realm = json.loads(REALM.read_text(encoding="utf-8"))
    smtp = realm["smtpServer"]
    assert smtp["from"].startswith("${SMTP_FROM")
    assert smtp["replyTo"].startswith("${SMTP_REPLY_TO")
    assert smtp["fromDisplayName"] == "BizPartnerCheck"
    assert realm["emailTheme"] == "bizpartnercheck"
    compose = (INFRA / "compose.deploy.yml").read_text(encoding="utf-8")
    for variable in ("SMTP_HOST", "SMTP_FROM", "SMTP_REPLY_TO", "SMTP_PASSWORD"):
        assert f"{variable}: ${{{variable}" in compose


def test_e_mail_subjects_exist_in_english_and_german() -> None:
    english, german = _messages("en"), _messages("de")
    assert english.keys() == german.keys()
    assert {
        "emailVerificationSubject",
        "executeActionsSubject",
        "passwordResetSubject",
    } <= (english.keys())
    subjects = [text for key, text in english.items() if key.endswith("Subject")]
    assert all(text.startswith("BizPartnerCheck: ") for text in subjects)
    # SCRUM-248: who registers has no administrator, and both texts need the link.
    for key in ("executeActionsBody", "executeActionsBodyHtml"):
        assert "administrator" not in english[key].lower()
        assert all(part in english[key] for part in ("{0}", "{3}", "{4}"))
    subjects = [text for key, text in german.items() if key.endswith("Subject")]
    assert all(text.startswith("BizPartnerCheck: ") for text in subjects)
    # SCRUM-248: who registers has no administrator, and both texts need the link.
    for key in ("executeActionsBody", "executeActionsBodyHtml"):
        assert "administrator" not in german[key].lower()
        assert all(part in german[key] for part in ("{0}", "{3}", "{4}"))
    assert "parent=keycloak" in (THEME / "theme.properties").read_text()


def test_no_personal_address_is_a_server_default() -> None:
    example = (INFRA / "deploy.env.example").read_text(encoding="utf-8")
    assert "fh-krems.ac.at" not in example
    assert "SMTP_REPLY_TO=" in example


# --- Settings the server passes on ----------------------------------------------


def test_the_server_passes_on_every_documented_setting() -> None:
    # FINANCIALS_SOURCE and others were documented but never reached the containers.
    compose = (INFRA / "compose.deploy.yml").read_text(encoding="utf-8")
    example = (INFRA / "deploy.env.example").read_text(encoding="utf-8")
    names = re.findall(r"^(?:# ?)?([A-Z][A-Z0-9_]+)=", example, re.MULTILINE)
    assert "FINANCIALS_SOURCE" in names
    assert [n for n in names if f"${{{n}" not in compose] == []


def test_the_setup_script_writes_every_required_setting() -> None:
    compose = (INFRA / "compose.deploy.yml").read_text(encoding="utf-8")
    script = (INFRA / "scripts" / "setup-staging.sh").read_text(encoding="utf-8")
    required = set(re.findall(r"\$\{([A-Z_]+):\?", compose))
    written = set(re.findall(r"^([A-Z_]+)=", script, re.MULTILINE))
    assert required - written == set()
