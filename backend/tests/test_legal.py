"""S9.4 / T9.4.3: one disclaimer text on the result screen, in the PDF and in the API docs."""

import re
from pathlib import Path

import pytest

from app.checks.overall import DISCLAIMER
from app.i18n import translate
from app.main import app
from app.reports.pdf import DISCLAIMER_DE

FRONTEND_TEXTS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n"


def frontend_disclaimer(language: str) -> str:
    """overall.disclaimer from the web app's texts (src/i18n/<language>/results.ts)."""
    source = (FRONTEND_TEXTS / language / "results.ts").read_text(encoding="utf-8")
    overall = source[source.index("export const overall") :]
    match = re.search(r"\bdisclaimer:\s*'((?:[^'\\]|\\.)*)'", overall)
    assert match, f"overall.disclaimer missing in {language}/results.ts"
    return match.group(1).replace("\\'", "'")


def test_german_disclaimer_is_the_shared_translation():
    assert DISCLAIMER_DE == translate(DISCLAIMER, "de")
    assert DISCLAIMER_DE != DISCLAIMER


@pytest.mark.parametrize(
    ("language", "expected"),
    [("en", DISCLAIMER), ("de", translate(DISCLAIMER, "de"))],
)
def test_web_app_shows_the_same_disclaimer(language, expected):
    assert frontend_disclaimer(language) == expected


def test_api_docs_show_the_disclaimer_in_both_languages():
    description = app.openapi()["info"]["description"]
    assert DISCLAIMER in description
    assert translate(DISCLAIMER, "de") in description
    for path in ("/imprint", "/privacy", "/terms"):
        assert path in description
