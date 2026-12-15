"""German and English answers (S9.2, T9.2.3).

The code writes its texts in English. The language of a request comes from
`Accept-Language` (the web app sends the language of the interface; an ERP can send
"de"). For German, the texts people read in a JSON answer are translated on the way
out, using the table in app/i18n/de.py:

    "This partner does not exist."           → "Diesen Partner gibt es nicht."
    "Please wait {seconds} seconds."         → "Bitte warten Sie {seconds} Sekunden."

A template's {placeholders} take any text; that text is translated too, so
"{reason} The number was not confirmed." also translates the reason.

Stored records (evidence, hashes) stay as they are: only answers are translated.
tests/test_i18n.py fails when a text in the code has no German translation.
"""

import re
from contextvars import ContextVar
from functools import lru_cache
from typing import Any, Literal

Language = Literal["de", "en"]

_language: ContextVar[Language] = ContextVar("language", default="en")

# Fields of JSON answers that hold text for people.
TEXT_FIELDS = frozenset(
    {"message", "summary", "overall_summary", "disclaimer", "explanation"}
)

_PLACEHOLDER = re.compile(r"\{[^{}]*\}")

# Optional pieces that sit right next to other values ("on the HFU list{as_of} {how}"):
# with a fixed shape, the match cannot split the sentence in the wrong place.
# Values with a known form get one too. Without it a lazy value can stay empty or take
# the next sentence, and the German text loses words:
#   "under {fn}{as_of}{details}."        the FN would end up in the details
#   "{names} {verb} not apply to ..."     {verb} would take the sentence before it
#   "Compared: {fields}."                 the list would take the BMF warning after it
_SHAPES = {
    "{as_of}": r"((?: as of \d{1,2} [A-Z][a-z]{2} \d{4})?)",
    "{named}": r"((?: \(.+?\))?)",
    "{by_keycloak_admin}": r"((?: by a Keycloak administrator)?)",
    "{note_text}": r"((?: Note from the ÖGK: .*)?)",
    "{since}": r"((?:, published .+?)?)",
    "{more}": r"((?: and \d+ more)?)",
    "{fn}": r"(FN \S+|this company register number)",
    "{verb}": r"(does|do|is|are)",
    "{fields}": r"([^.]*?)",
    "{f' (details)' if details else ''}": r"((?: \(.+\))?)",
}
# Lists of sources or compared details: "VAT number and company name" is translated
# name by name (_source_list).
_LISTS = frozenset({"{listed}", "{fields}"})
_MONTHS = {"Mar": "März", "May": "Mai", "Oct": "Okt", "Dec": "Dez"}
# A day as the code writes it: "2 Dec 2026".
_DAY = re.compile(r"(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ\"(])")


def language_from_header(value: str | None) -> Language:
    """'de-AT,de;q=0.9,en;q=0.8' → 'de'. The first supported language wins."""
    for part in (value or "").split(","):
        tag = part.split(";")[0].strip().lower()
        if tag.startswith("de"):
            return "de"
        if tag.startswith("en"):
            return "en"
    return "en"


def current_language() -> Language:
    return _language.get()


def set_language(language: Language) -> Any:
    """Sets the language of this request; returns a token for reset_language."""
    return _language.set(language)


def reset_language(token: Any) -> None:
    _language.reset(token)


class _Template:
    __slots__ = ("english", "german", "pattern", "names", "literal")

    def __init__(self, english: str, german: str) -> None:
        self.english = english
        self.german = german
        self.names = [m.group(0) for m in _PLACEHOLDER.finditer(english)]
        parts = _PLACEHOLDER.split(english)
        # Lazy groups, anchored at both ends, so the literal parts decide where a
        # value ends; optional pieces have a fixed shape (_SHAPES).
        regex = re.escape(parts[0])
        for name, part in zip(self.names, parts[1:], strict=True):
            # A list of sources is part of one sentence: it never holds a full stop.
            shape = r"([^.]*?)" if "_names(" in name else _SHAPES.get(name, "(.*?)")
            regex += shape + re.escape(part)
        self.pattern = re.compile(rf"^{regex}$", re.DOTALL)
        # More fixed text first: the more specific template wins.
        self.literal = sum(len(part) for part in parts)


@lru_cache(maxsize=1)
def _tables() -> tuple[dict[str, str], tuple[_Template, ...]]:
    from app.i18n.de import GERMAN

    table = dict(GERMAN)
    # A piece the code adds to a sentence starts with a space (" Warning: the BMF
    # list is older ..."). Split into sentences it has none, so it is known both ways.
    for english, german in GERMAN.items():
        if english.startswith(" ") and english.strip() not in table:
            table[english.strip()] = german.strip()
    exact = {en: de for en, de in table.items() if not _PLACEHOLDER.search(en)}
    templates = sorted(
        (_Template(en, de) for en, de in table.items() if _PLACEHOLDER.search(en)),
        key=lambda template: -template.literal,
    )
    return exact, tuple(templates)


def translate(text: str, language: Language | None = None, _depth: int = 0) -> str:
    """The German text for an English one; unknown texts (names, numbers) stay."""
    if (language or current_language()) != "de" or not text or _depth > 6:
        return text
    exact, templates = _tables()
    if text in exact:
        return exact[text]
    for template in templates:
        match = template.pattern.match(text)
        if match is None:
            continue
        result = template.german
        for name, value in zip(template.names, match.groups(), strict=True):
            if "_names(" in name or name in _LISTS:
                translated = _source_list(value)
            elif name == "{parsed}":
                # "Dec 2026" → "Dez 2026"
                month, _, year = value.partition(" ")
                translated = f"{_MONTHS.get(month, month)} {year}".strip()
            elif day := _DAY.fullmatch(value):
                # "2 Dec 2026" → "2. Dez 2026"
                number, month, year = day.groups()
                translated = f"{number}. {_MONTHS.get(month, month)} {year}"
            else:
                # A text is translated too; a name, number or date stays as it is.
                translated = translate(value, "de", _depth + 1)
            result = result.replace(name, translated)
        return result
    # Several sentences, e.g. an overall summary: the longest known run of sentences
    # first, so a template of two sentences still matches as a whole.
    sentences = _SENTENCE_END.split(text)
    if len(sentences) > 1:
        parts: list[str] = []
        start = 0
        while start < len(sentences):
            for end in range(len(sentences), start, -1):
                chunk = " ".join(sentences[start:end])
                if end - start == 1 or _known(chunk, exact, templates):
                    parts.append(translate(chunk, "de", _depth + 1))
                    start = end
                    break
        return " ".join(parts)
    return text


def _known(text: str, exact: dict[str, str], templates: tuple[_Template, ...]) -> bool:
    return text in exact or any(t.pattern.match(text) for t in templates)


def _source_list(text: str) -> str:
    """'VIES, the BMF list and GISA' → 'VIES, die BMF-Liste und GISA' (also "a; b")."""
    if "; " in text:
        return "; ".join(_source_list(part) for part in text.split("; "))
    exact, _ = _tables()
    head, _, last = text.rpartition(" and ")
    names = [*head.split(", "), last] if head else [last]
    german = [
        exact.get(name, exact.get(name[:1].lower() + name[1:], name)) for name in names
    ]
    if len(german) == 1:
        return german[0]
    return f"{', '.join(german[:-1])} und {german[-1]}"


def translate_answer(data: Any, language: Language) -> Any:
    """Translates the text fields of a JSON answer, at any depth."""
    if language != "de":
        return data
    if isinstance(data, dict):
        return {
            key: translate(value, language)
            if key in TEXT_FIELDS and isinstance(value, str)
            else translate_answer(value, language)
            for key, value in data.items()
        }
    if isinstance(data, list):
        return [translate_answer(item, language) for item in data]
    return data
