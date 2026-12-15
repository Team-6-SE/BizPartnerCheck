"""Finds the English texts in the code that people read, for the German table (S9.2).

Texts are found where they are written:
- the message of api_error(...) and error_body(...), and of exceptions (InvalidVatNumber(...))
- what describe(...) returns (the explanation of a check result)
- summary= of security log entries and message= of other answers
- constants named *_EXPLANATION, *_MESSAGE or DISCLAIMER

An f-string becomes a template: f"Please wait {seconds} seconds." → "Please wait {seconds} seconds."
tests/test_i18n.py fails when one of them has no German text.
"""

import ast
import re
from collections.abc import Iterator
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
_PLACEHOLDERS = re.compile(r"\{[^{}]*\}")

CALLS = {
    "api_error": 2,
    "error_body": 1,
    "_unauthorized": 1,
    "require_role": 1,
    # Messages of exceptions that become an answer: TokenError(code, message) is the
    # 401 of a sign-in or API token, ImportAlreadyRunning(message) a 409.
    "TokenError": 1,
    "ImportAlreadyRunning": 0,
}
KEYWORDS = {"message", "summary", "explanation"}
FUNCTIONS = {
    "describe",
    "_summary",
    "_green_summary",
    "_stale_warning",
    "_compared",
    "_why_unknown",
    "compare",
    "_not_set_up",
}
CONSTANT_SUFFIXES = (
    "_EXPLANATION",
    "_MESSAGE",
    "_MESSAGES",
    "_REASONS",
    "DISCLAIMER",
    "SOURCE_NAMES",
)


def template(node: ast.expr) -> str | None:
    """The text of a string literal or f-string; None for anything else."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                parts.append(str(value.value))
            elif isinstance(value, ast.FormattedValue):
                # Braces inside the expression (a nested f-string) would end the
                # placeholder early: leave them out of its name.
                name = ast.unparse(value.value).replace("{", "").replace("}", "")
                parts.append("{" + name + "}")
        return "".join(parts)
    return None


def _call_name(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _texts(tree: ast.AST) -> Iterator[ast.expr]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_name(node) or ""
            # Exceptions whose message reaches the user: InvalidVatNumber("..."), ...
            if re.fullmatch(r"Invalid\w+|\w+Error", name) and node.args:
                yield node.args[0]
            position = CALLS.get(name)
            if position is not None and len(node.args) > position:
                yield node.args[position]
            for keyword in node.keywords:
                if keyword.arg in KEYWORDS:
                    yield keyword.value
        elif isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS:
            for inner in ast.walk(node):
                if isinstance(inner, ast.Return) and inner.value is not None:
                    yield inner.value
                elif (
                    isinstance(inner, ast.Call)
                    and _call_name(inner) == "append"
                    and inner.args
                ):
                    yield inner.args[0]
                elif (
                    isinstance(inner, ast.Assign)
                    and isinstance(inner.value, ast.Call)
                    and _call_name(inner.value) == "get"
                    and len(inner.value.args) > 1
                ):
                    yield inner.value.args[1]
                elif isinstance(inner, ast.List):
                    yield from inner.elts
                elif isinstance(inner, (ast.Assign, ast.AugAssign)) and isinstance(
                    inner.value, (ast.Constant, ast.JoinedStr, ast.BoolOp, ast.IfExp)
                ):
                    # who = event.subject_email or "a user"
                    yield inner.value
                elif isinstance(inner, ast.Assign) and isinstance(
                    inner.value, ast.Tuple
                ):
                    # state, text = "held", f"GISA lists ..."
                    yield from inner.value.elts
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(name.endswith(CONSTANT_SUFFIXES) for name in names):
                if isinstance(node.value, ast.Dict):
                    yield from (v for v in node.value.values if v is not None)
                else:
                    yield node.value


def _pieces(node: ast.expr) -> Iterator[ast.expr]:
    """The texts inside a choice or a sum: "a" if x else "b", "a" + ("b" if x else "")."""
    if isinstance(node, ast.IfExp):
        yield from _pieces(node.body)
        yield from _pieces(node.orelse)
    elif isinstance(node, ast.BoolOp):
        for value in node.values:
            yield from _pieces(value)
    elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        yield from _pieces(node.left)
        yield from _pieces(node.right)
    else:
        yield node


def _is_text(text: str) -> bool:
    """A sentence for people, not a code like "vat_number" or an empty string."""
    words = _PLACEHOLDERS.sub(" ", text).split()
    return len(words) >= 2 and any(c.isalpha() for c in "".join(words))


def english_texts(root: Path = APP) -> dict[str, str]:
    """Template → "file:line" of the first place it is used."""
    found: dict[str, str] = {}
    for path in sorted(root.rglob("*.py")):
        if "migrations" in path.parts or "i18n" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in _texts(tree):
            for piece in _pieces(node):
                text = template(piece)
                if text and _is_text(text):
                    found.setdefault(
                        text, f"{path.relative_to(root.parent)}:{piece.lineno}"
                    )
    return found


if __name__ == "__main__":
    for text, where in english_texts().items():
        print(f"{where}\t{text}")
