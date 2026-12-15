"""German and English answers (S9.2, SCRUM-32)."""

import datetime as dt
import itertools
import re

import pytest
from fastapi.testclient import TestClient

from app.adapters import hfu, vies
from app.adapters.base import CheckStatus
from app.checks.overall import overall_result
from app.i18n import language_from_header, translate, translate_answer
from app.i18n.de import GERMAN
from app.i18n.extract import english_texts
from app.main import app


def missing_german(table: dict[str, str]) -> list[str]:
    """Texts in the code without a German translation."""
    return [
        f"{where}: {text}"
        for text, where in english_texts().items()
        if text not in table
    ]


def test_every_text_in_the_code_has_a_german_translation():
    # Fails the build (CI runs pytest) when someone adds a text without German.
    assert missing_german(GERMAN) == []


def test_a_removed_translation_is_noticed():
    table = dict(GERMAN)
    del table["This partner does not exist."]
    assert [m.split(": ", 1)[1] for m in missing_german(table)] == [
        "This partner does not exist."
    ]


def test_german_texts_keep_the_placeholders_they_need():
    for english, german in GERMAN.items():
        assert german.strip(), english
        # Every German placeholder must exist in English (it could never be filled).
        for name in re.findall(r"\{[^{}]*\}", german):
            assert name in english, f"{name} in {german!r}"


@pytest.mark.parametrize(
    ("header", "language"),
    [
        ("de-AT,de;q=0.9,en;q=0.8", "de"),
        ("de", "de"),
        ("en-GB,en;q=0.9", "en"),
        ("fr-FR,de;q=0.5", "de"),
        ("fr", "en"),
        ("", "en"),
        (None, "en"),
    ],
)
def test_language_from_header(header, language):
    assert language_from_header(header) == language


def test_english_stays_english():
    assert (
        translate("This partner does not exist.", "en")
        == "This partner does not exist."
    )


def test_error_message():
    assert (
        translate("This partner does not exist.", "de")
        == "Diesen Partner gibt es nicht."
    )


def test_template_with_a_value():
    assert (
        translate(
            "Too many requests with this API token. Please wait 12 seconds.", "de"
        )
        == "Zu viele Anfragen mit diesem API-Token. Bitte warten Sie 12 Sekunden."
    )


def test_a_value_that_is_a_text_itself_is_translated_too():
    text = vies.describe(CheckStatus.ERROR, {"error": "SERVICE_UNAVAILABLE"})
    assert translate(text, "de") == (
        "VIES ist gerade nicht verfügbar. Die Nummer wurde nicht bestätigt. "
        "Bitte versuchen Sie es später erneut."
    )


def test_names_and_dates_in_a_text_stay():
    raw = {
        "stichtag": "2026-12-16",
        "auftragnehmerRS": [
            {"auftragnehmerName": "Smith and Partner GmbH", "hfuListeDgJN": "J"}
        ],
    }
    text = hfu.describe(CheckStatus.OK, raw)
    german = translate(text, "de")
    assert german.startswith(
        "Dieser Partner (Smith and Partner GmbH) steht auf der HFU-Liste (Stand 16. Dez 2026) als Dienstgeber:"
    ), german


def test_overall_summary_with_a_list_of_sources():
    result = overall_result(
        ["VIES", "BMF"], {"VIES": CheckStatus.FINDING, "BMF": CheckStatus.FINDING}
    )
    assert result.summary == "A problem was found by VIES and the BMF list."
    assert (
        translate(result.summary, "de")
        == "Ein Problem wurde gefunden von: VIES und die BMF-Liste."
    )


def test_unknown_text_stays_as_it_is():
    assert translate("Muster Bau GmbH", "de") == "Muster Bau GmbH"


def test_only_text_fields_of_an_answer_are_translated():
    answer = {
        "detail": {
            "code": "partner_not_found",
            "message": "This partner does not exist.",
        },
        "items": [
            {"company_name": "This partner does not exist.", "summary": "Signed out"}
        ],
    }
    assert translate_answer(answer, "de") == {
        "detail": {
            "code": "partner_not_found",
            "message": "Diesen Partner gibt es nicht.",
        },
        "items": [
            {"company_name": "This partner does not exist.", "summary": "Abgemeldet"}
        ],
    }


def test_api_answers_in_the_language_of_the_request():
    client = TestClient(app)
    german = client.get(
        "/api/v1/partners", headers={"Accept-Language": "de-AT,de;q=0.9"}
    )
    english = client.get("/api/v1/partners", headers={"Accept-Language": "en"})

    assert german.status_code == english.status_code == 401
    assert german.json()["detail"] == {
        "code": "not_authenticated",
        "message": "Bitte melden Sie sich an.",
    }
    assert german.headers["content-language"] == "de"
    assert german.headers["www-authenticate"] == "Bearer"
    assert english.json()["detail"]["message"] == "Please sign in."


def test_dates_are_not_touched():
    # Only text fields change; everything else is passed on as it is.
    stamp = dt.datetime(2026, 12, 7, tzinfo=dt.UTC).isoformat()
    assert translate_answer({"checked_at": stamp}, "de") == {"checked_at": stamp}


def test_summary_of_several_sentences():
    result = overall_result(
        ["VIES", "BMF", "HFU"],
        {
            "VIES": CheckStatus.FINDING,
            "BMF": CheckStatus.FINDING,
            "HFU": CheckStatus.ERROR,
        },
    )
    assert translate(result.summary, "de") == (
        "Ein Problem wurde gefunden von: VIES und die BMF-Liste. "
        "Nicht geprüft werden konnte: die HFU-Liste. Das Ergebnis ist daher nicht "
        "vollständig. Bitte prüfen Sie später erneut."
    )


def test_bmf_explanation_with_its_pieces():
    text = (
        "This partner is on the BMF list of fake companies (Scheinunternehmen): "
        "Bauer Consulting GmbH, published 9 Nov 2026, same VAT number."
    )
    assert translate(text, "de") == (
        "Dieser Partner steht auf der BMF-Liste der Scheinunternehmen: "
        "Bauer Consulting GmbH, veröffentlicht am 9. Nov 2026, gleiche UID-Nummer."
    )


def test_not_applicable_explanation():
    assert (
        translate("No company register number, Firmenbuch does not apply.", "de")
        == "Keine Firmenbuchnummer, Firmenbuch trifft nicht zu."
    )


def test_validation_message():
    assert (
        translate("A VAT number has at most 14 characters, e.g. ATU12345678.", "de")
        == "Eine UID-Nummer hat höchstens 14 Zeichen, z. B. ATU12345678."
    )


# --- Found in the sprint 4 review: German texts that lost or kept English words --------


def test_firmenbuch_registered_with_date_and_details():
    text = (
        "Huber Bau GmbH is registered in the Firmenbuch under FN 123456a as of "
        "2 Dec 2026 (Gesellschaft mit beschränkter Haftung, seat St. Pölten). No "
        "deletion, insolvency or liquidation is recorded."
    )
    assert translate(text, "de") == (
        "Huber Bau GmbH ist im Firmenbuch unter FN 123456a eingetragen (Stand 2. Dez "
        "2026) (Gesellschaft mit beschränkter Haftung, Sitz St. Pölten). Es ist keine "
        "Löschung, Insolvenz oder Liquidation vermerkt."
    )


def test_firmenbuch_registered_with_seat_only():
    text = (
        "Huber Bau GmbH is registered in the Firmenbuch under FN 123456a (seat Wien). "
        "No deletion, insolvency or liquidation is recorded."
    )
    assert translate(text, "de") == (
        "Huber Bau GmbH ist im Firmenbuch unter FN 123456a eingetragen (Sitz Wien). "
        "Es ist keine Löschung, Insolvenz oder Liquidation vermerkt."
    )


def test_bmf_not_listed_with_compared_details_and_old_list():
    text = (
        "This partner is not on the BMF list of fake companies. Compared: VAT number "
        "and company name. Warning: the BMF list is older than 24 hours (last import "
        "2 Dec 2026), so the newest entries may be missing."
    )
    assert translate(text, "de") == (
        "Dieser Partner steht nicht auf der BMF-Liste der Scheinunternehmen. "
        "Verglichen: UID-Nummer und Firmenname. Achtung: Die BMF-Liste ist älter als "
        "24 Stunden (letzter Import 2. Dez 2026), daher fehlen möglicherweise die "
        "neuesten Einträge."
    )


def test_bmf_not_listed_without_a_company_name():
    text = (
        "This partner is not on the BMF list of fake companies. Compared: VAT number. "
        "No company name is known yet, so names were not compared (run the VIES check "
        "first)."
    )
    assert translate(text, "de") == (
        "Dieser Partner steht nicht auf der BMF-Liste der Scheinunternehmen. "
        "Verglichen: UID-Nummer. Es ist noch kein Firmenname bekannt, daher wurden "
        "keine Namen verglichen (führen Sie zuerst die VIES-Prüfung aus)."
    )


def test_green_summary_of_a_partner_from_another_eu_country():
    # S5.4: the register sources do not apply. The German used to keep only "No.".
    result = overall_result(
        ["VIES", "BMF", "HFU", "FIRMENBUCH", "GISA"],
        {
            "VIES": CheckStatus.OK,
            "BMF": CheckStatus.OK,
            "HFU": CheckStatus.NOT_APPLICABLE,
            "FIRMENBUCH": CheckStatus.NOT_APPLICABLE,
            "GISA": CheckStatus.NOT_APPLICABLE,
        },
    )
    assert translate(result.summary, "de") == (
        "Keine Probleme gefunden von: VIES und die BMF-Liste. Für diesen Partner "
        "nicht anwendbar: die HFU-Liste, das Firmenbuch und GISA."
    )


def test_summary_with_sources_not_set_up():
    result = overall_result(
        ["VIES", "BMF", "HFU"],
        {"VIES": CheckStatus.OK, "BMF": CheckStatus.OK, "HFU": CheckStatus.OK},
        not_checked=["FIRMENBUCH", "GISA"],
    )
    assert translate(result.summary, "de") == (
        "Keine Probleme gefunden von: VIES, die BMF-Liste und die HFU-Liste. Auf "
        "diesem Server nicht eingerichtet und daher nicht geprüft: das Firmenbuch und "
        "GISA."
    )


def test_every_overall_summary_is_fully_german():
    """Every mix of answers of the five sources: no English left, no source lost."""
    sources = ["VIES", "BMF", "HFU", "FIRMENBUCH", "GISA"]
    german_names = ["VIES", "BMF-Liste", "HFU-Liste", "Firmenbuch", "GISA"]
    states = [
        CheckStatus.OK,
        CheckStatus.FINDING,
        CheckStatus.REVIEW,
        CheckStatus.ERROR,
        CheckStatus.NOT_APPLICABLE,
        None,
    ]
    english = re.compile(
        r"\b(the|and|by|was|were|found|not apply|not set up|could not|checked)\b"
    )
    for combination in itertools.product(states, repeat=len(sources)):
        statuses = {s: st for s, st in zip(sources, combination) if st is not None}
        not_checked = [] if "GISA" in statuses else ["GISA"]
        summary = overall_result(sources, statuses, not_checked=not_checked).summary
        german = translate(summary, "de")
        assert not english.search(german), (summary, german)
        for source, name in zip(sources, german_names):
            if source in summary.upper().replace("THE ", "").replace(" LIST", ""):
                assert name in german, (summary, german)


def test_messages_of_sign_in_and_api_token_errors():
    assert translate("This API token has been revoked.", "de") == (
        "Dieser API-Token wurde widerrufen."
    )
    assert translate("Your session has expired. Please sign in again.", "de") == (
        "Ihre Sitzung ist abgelaufen. Bitte melden Sie sich erneut an."
    )


@pytest.mark.parametrize(
    ("english", "german"),
    [
        (
            "Signed in with password and one-time code",
            "Mit Passwort und Einmalcode angemeldet",
        ),
        (
            "Sign-in failed: wrong password or one-time code",
            "Anmeldung fehlgeschlagen: falsches Passwort oder falscher Einmalcode",
        ),
        (
            "anna.huber@firma.at signed out of all sessions",
            "anna.huber@firma.at von allen Sitzungen abgemeldet",
        ),
        (
            "Role checker given to anna.huber@firma.at by a Keycloak administrator",
            "Rolle checker an anna.huber@firma.at vergeben durch einen "
            "Keycloak-Administrator",
        ),
        (
            "Account locked after too many failed sign-ins (permanently)",
            "Konto nach zu vielen fehlgeschlagenen Anmeldungen dauerhaft gesperrt",
        ),
    ],
)
def test_security_log_entries(english, german):
    # The e-mail in front ("{who}") used to be refused by the shape of the HFU name.
    assert translate(english, "de") == german
