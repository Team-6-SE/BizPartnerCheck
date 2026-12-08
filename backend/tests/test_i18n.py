"""German and English answers (S9.2, SCRUM-32)."""

import datetime as dt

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
        for name in __import__("re").findall(r"\{[^{}]*\}", german):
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
        "Bauer Consulting GmbH, veröffentlicht am 9 Nov 2026, gleiche UID-Nummer."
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
