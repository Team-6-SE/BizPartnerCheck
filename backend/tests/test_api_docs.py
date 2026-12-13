"""The published OpenAPI document (SCRUM-215, T7.3.1). See app/api_docs."""

import ast
import pathlib
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api_docs import DOCS_URL, OPENAPI_URL, common_errors
from app.api_docs.errors import ENDPOINT_ERRORS, MESSAGES, ErrorResponse
from app.main import app

APP_DIR = pathlib.Path(__file__).resolve().parents[1] / "app"
METHODS = ("get", "post", "put", "patch", "delete")


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    return app.openapi()


def operations(spec: dict[str, Any]):
    for path, items in spec["paths"].items():
        for method, operation in items.items():
            if method in METHODS:
                yield method.upper(), path, operation


# --- Published without a token -------------------------------------------------


def test_document_is_published_without_token(anonymous_client: TestClient) -> None:
    response = anonymous_client.get(OPENAPI_URL)

    assert response.status_code == 200
    document = response.json()
    assert document["openapi"].startswith("3.1")
    assert document["info"]["version"] == "1.0.0"
    assert "/api/v1/checks" in document["paths"]


def test_swagger_ui_is_published_without_token(anonymous_client: TestClient) -> None:
    response = anonymous_client.get(DOCS_URL)

    assert response.status_code == 200
    assert OPENAPI_URL in response.text


def test_old_document_path_is_gone(anonymous_client: TestClient) -> None:
    assert anonymous_client.get("/openapi.json").status_code == 404
    assert anonymous_client.get("/docs").status_code == 404


def test_document_is_not_translated(anonymous_client: TestClient) -> None:
    english = anonymous_client.get(OPENAPI_URL).json()
    german = anonymous_client.get(OPENAPI_URL, headers={"Accept-Language": "de"}).json()

    assert german == english


# --- Every endpoint is described --------------------------------------------------


def test_every_endpoint_has_summary_description_and_tag(spec: dict[str, Any]) -> None:
    missing = [
        f"{method} {path}"
        for method, path, operation in operations(spec)
        if not (
            operation.get("summary")
            and operation.get("description")
            and operation.get("tags")
        )
    ]

    assert missing == []


def test_every_endpoint_is_listed_in_the_error_table(spec: dict[str, Any]) -> None:
    documented = {(method, path) for method, path, _ in operations(spec)}

    assert documented - set(ENDPOINT_ERRORS) == set(), "add them to ENDPOINT_ERRORS"
    assert set(ENDPOINT_ERRORS) - documented == set(), "endpoint no longer exists"


def test_every_success_answer_has_an_example(spec: dict[str, Any]) -> None:
    missing = []
    for method, path, operation in operations(spec):
        for status, answer in operation["responses"].items():
            if not status.startswith("2"):
                continue
            for media_type, content in answer.get("content", {}).items():
                binary = content.get("schema", {}).get("format") == "binary"
                if not binary and "example" not in content:
                    missing.append(f"{method} {path} {status} {media_type}")

    assert missing == []


def test_every_request_body_has_an_example(spec: dict[str, Any]) -> None:
    missing = [
        f"{method} {path}"
        for method, path, operation in operations(spec)
        for content in operation.get("requestBody", {}).get("content", {}).values()
        if "example" not in content and "examples" not in content
    ]

    assert missing == []


def test_every_error_uses_the_common_error_body(spec: dict[str, Any]) -> None:
    for method, path, operation in operations(spec):
        for status, answer in operation["responses"].items():
            if status.startswith("2"):
                continue
            content = answer["content"]["application/json"]
            assert content["schema"] == {"$ref": "#/components/schemas/ErrorResponse"}
            for code, example in content["examples"].items():
                assert example["value"]["detail"]["code"] == code
                ErrorResponse.model_validate(example["value"])


def test_fastapi_validation_error_schema_is_replaced(spec: dict[str, Any]) -> None:
    assert "HTTPValidationError" not in spec["components"]["schemas"]
    assert "ErrorResponse" in spec["components"]["schemas"]


def test_check_api_documents_its_errors(spec: dict[str, Any]) -> None:
    responses = spec["paths"]["/api/v1/checks"]["post"]["responses"]

    def codes(status: str) -> set[str]:
        return set(responses[status]["content"]["application/json"]["examples"])

    assert {"200", "202"} <= set(responses)
    assert codes("401") == {
        "not_authenticated",
        "invalid_token",
        "token_expired",
        "token_revoked",
    }
    assert {"forbidden", "organization_suspended"} <= codes("403")
    assert {"partner_mismatch", "idempotency_key_reused"} <= codes("409")
    assert {"invalid_request", "missing_identifier", "unknown_trade"} <= codes("422")
    assert codes("429") == {"rate_limited"}
    assert "Retry-After" in responses["429"]["headers"]


def test_public_endpoints_do_not_document_sign_in_errors(
    spec: dict[str, Any],
) -> None:
    registration = spec["paths"]["/api/v1/registration"]["post"]["responses"]
    health = spec["paths"]["/health"]["get"]["responses"]

    assert "401" not in registration
    assert set(health) == {"200"}


def test_me_does_not_document_forbidden() -> None:
    operation = app.openapi()["paths"]["/api/v1/me"]["get"]

    assert 403 not in common_errors("/api/v1/me", operation, None)


# --- The error codes are the real ones ------------------------------------------


def _codes_in_source() -> set[str]:
    """Every literal error code passed to api_error, error_body or TokenError."""
    codes = set()
    for file in APP_DIR.rglob("*.py"):
        if "api_docs" in file.parts:
            continue
        for node in ast.walk(ast.parse(file.read_text())):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = (
                func.attr
                if isinstance(func, ast.Attribute)
                else getattr(func, "id", "")
            )
            position = {"api_error": 1, "error_body": 0, "TokenError": 0}.get(name)
            if position is None or len(node.args) <= position:
                continue
            argument = node.args[position]
            if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                codes.add(argument.value)
    return codes


def test_every_error_code_of_the_api_is_documented() -> None:
    assert _codes_in_source() - set(MESSAGES) == set()


def test_every_documented_error_code_exists() -> None:
    documented = set(MESSAGES) | {
        code
        for errors in ENDPOINT_ERRORS.values()
        for c in errors.values()
        for code in c
    }

    assert documented - _codes_in_source() == set()


def test_a_real_error_matches_the_documented_body(
    client: TestClient, spec: dict[str, Any]
) -> None:
    response = client.get(f"/api/v1/checks/{uuid.uuid4()}")

    assert response.status_code == 404
    body = ErrorResponse.model_validate(response.json())
    documented = spec["paths"]["/api/v1/checks/{check_id}"]["get"]["responses"]["404"]
    assert body.detail.code in documented["content"]["application/json"]["examples"]


def test_a_real_validation_error_matches_the_documented_body(
    client: TestClient,
) -> None:
    response = client.post("/api/v1/checks", json={"vat_number": 5})

    assert response.status_code == 422
    assert ErrorResponse.model_validate(response.json()).detail.code == (
        "invalid_request"
    )


# --- The examples fit their schemas ---------------------------------------------


def _resolve(spec: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in schema:
        schema = spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    return schema


TYPES = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "array": list,
    "object": dict,
    "null": type(None),
}


def _problems(spec: dict[str, Any], schema: dict[str, Any], value: Any, at: str):
    """Where the value does not fit the schema (a small JSON Schema check)."""
    schema = _resolve(spec, schema)
    if "anyOf" in schema:
        options = [list(_problems(spec, s, value, at)) for s in schema["anyOf"]]
        if all(options):
            yield f"{at}: fits none of {len(options)} options: {options}"
        return
    expected = schema.get("type")
    if expected:
        allowed = expected if isinstance(expected, list) else [expected]
        is_bool = isinstance(value, bool)
        if not any(
            isinstance(value, TYPES[t]) and not (is_bool and t in ("integer", "number"))
            for t in allowed
        ):
            yield f"{at}: {value!r} is not {expected}"
            return
    if "enum" in schema and value not in schema["enum"]:
        yield f"{at}: {value!r} not in {schema['enum']}"
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                yield f"{at}.{name}: missing"
        for name, item in value.items():
            if name in properties:
                yield from _problems(spec, properties[name], item, f"{at}.{name}")
            elif properties and schema.get("additionalProperties") is not True:
                yield f"{at}.{name}: not in the schema"
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            yield from _problems(spec, schema["items"], item, f"{at}[{index}]")


def test_every_example_fits_its_schema(spec: dict[str, Any]) -> None:
    problems = []
    for method, path, operation in operations(spec):
        bodies = [
            (f"{status}", content)
            for status, answer in operation["responses"].items()
            for content in answer.get("content", {}).values()
        ]
        bodies += [
            ("request", content)
            for content in operation.get("requestBody", {}).get("content", {}).values()
        ]
        for where, content in bodies:
            examples = [content["example"]] if "example" in content else []
            examples += [e["value"] for e in content.get("examples", {}).values()]
            for example in examples:
                problems += [
                    f"{method} {path} {where}{problem}"
                    for problem in _problems(spec, content["schema"], example, "")
                ]

    assert problems == []
