"""The OpenAPI 3.1 document of the API (SCRUM-215, T7.3.1).

Published without sign-in at /api/v1/openapi.json, with Swagger UI at /api/v1/docs
(both under /api, so they work behind the staging proxy too).

FastAPI writes the document from the routes; this module adds what it cannot know:
- the error responses of every endpoint, with the uniform error body and an example
  for every error code (app/api_docs/errors.py),
- an example for every request and answer (app/api_docs/examples.py),
- descriptions of the tags and of the access token.
"""

from typing import Any

from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.openapi.utils import get_openapi
from fastapi.routing import APIRoute, iter_route_contexts
from pydantic.json_schema import models_json_schema

from app.api_docs.errors import (
    ENDPOINT_ERRORS,
    FIELDS,
    MESSAGES,
    STATUS_DESCRIPTIONS,
    ErrorResponse,
)
from app.api_docs.examples import (
    FILE_RESPONSES,
    OPERATION_EXAMPLES,
    REQUEST_EXAMPLES,
    SCHEMA_EXAMPLES,
)

OPENAPI_URL = "/api/v1/openapi.json"
DOCS_URL = "/api/v1/docs"
# Paths under /api/v1 that work without an access token.
PUBLIC_PATHS = {OPENAPI_URL, DOCS_URL, "/api/v1/registration"}

ERROR_REF = {"$ref": "#/components/schemas/ErrorResponse"}
METHODS = ("get", "post", "put", "patch", "delete")

# Shown in this order; the check API first, because most integrations need only it.
TAGS = [
    {
        "name": "check API",
        "description": "Check a partner from ERP software: start a check with the "
        "partner's numbers, then poll it until it has finished.",
    },
    {
        "name": "check runs",
        "description": "Check runs of a known partner, their evidence records and the "
        "trades a check can require.",
    },
    {"name": "history", "description": "All check runs of the organisation."},
    {"name": "reports", "description": "The PDF report of a finished check run."},
    {"name": "check notes", "description": "Notes and decisions on a check run."},
    {
        "name": "partners",
        "description": "The organisation's business partners, single-source checks "
        "and the search in the company register.",
    },
    {"name": "account", "description": "The signed-in user or API token."},
    {
        "name": "organization",
        "description": "Settings, export and deletion of the organisation "
        "(organisation admins).",
    },
    {"name": "security", "description": "The security log (organisation admins)."},
    {"name": "user management", "description": "Users of the organisation."},
    {"name": "api tokens", "description": "API tokens for ERP software."},
    {
        "name": "platform administration",
        "description": "Organisations of the platform (platform admins).",
    },
    {"name": "platform admin", "description": "The BMF list import (platform admins)."},
    {"name": "registration", "description": "Self-registration of a new organisation."},
    {"name": "system", "description": "Health check for monitoring."},
]

SUCCESS_DESCRIPTIONS = {
    "200": "OK",
    "201": "Created",
    "202": "Accepted: the checks run in the background. Poll the check (or run) "
    "until `status` is `complete` or `incomplete`.",
}

BEARER_DESCRIPTION = (
    "An access token from Keycloak: for ERP software the client credentials of an "
    "API token (POST to its token URL with grant_type=client_credentials), for "
    "people the sign-in of the web app. Access tokens are valid for 5 minutes."
)


def install(app: FastAPI) -> None:
    """Replace FastAPI's document with the complete one (built once, then cached)."""

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            app.openapi_schema = build(app)
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]


def build(app: FastAPI) -> dict[str, Any]:
    spec = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=TAGS,
    )
    schemas = spec.setdefault("components", {}).setdefault("schemas", {})
    _, error_schema = models_json_schema(
        [(ErrorResponse, "validation")],
        ref_template="#/components/schemas/{model}",
    )
    schemas.update(error_schema["$defs"])
    # FastAPI's own 422 body; ours looks like every other error (app/main.py).
    schemas.pop("HTTPValidationError", None)
    schemas.pop("ValidationError", None)
    for scheme in spec["components"].get("securitySchemes", {}).values():
        scheme.setdefault("bearerFormat", "JWT")
        scheme.setdefault("description", BEARER_DESCRIPTION)

    # Routes of included routers are resolved lazily; this gives their final form.
    routes = {
        (method.upper(), route.path_format): route
        for route in iter_route_contexts(app.routes)
        if isinstance(route.original_route, APIRoute)
        for method in route.methods or ()
    }
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            if method not in METHODS:
                continue
            key = (method.upper(), path)
            _add_errors(operation, key, routes.get(key))
            _add_answer_examples(operation, key)
            _add_request_examples(operation, key)
    return spec


def common_errors(
    path: str, operation: dict[str, Any], route: Any
) -> dict[int, tuple[str, ...]]:
    """Errors that do not depend on what the endpoint does."""
    errors: dict[int, tuple[str, ...]] = {}
    protected = path.startswith("/api/v1") and path not in PUBLIC_PATHS
    if protected:
        errors[401] = (
            "not_authenticated",
            "invalid_token",
            "token_expired",
            "token_revoked",
        )
        names = _dependency_names(route.dependant) if route else set()
        forbidden = ()
        if names & {"require_business_role", "check"}:
            forbidden += ("forbidden",)
        if "get_current_organization_id" in names:
            forbidden += ("no_organization",)
        if forbidden:
            errors[403] = forbidden
    if operation.get("parameters") or operation.get("requestBody"):
        errors[422] = ("invalid_request",)
    if protected:
        errors[429] = ("rate_limited",)
    if path != "/health":
        errors[503] = (
            ("auth_unavailable", "database_unavailable")
            if protected
            else ("database_unavailable",)
        )
    return errors


def _dependency_names(dependant: Dependant) -> set[str]:
    names = set()
    for sub in dependant.dependencies:
        if sub.call is not None:
            names.add(getattr(sub.call, "__name__", ""))
        names |= _dependency_names(sub)
    return names


def _add_errors(operation: dict[str, Any], key: tuple[str, str], route: Any) -> None:
    method, path = key
    errors = common_errors(path, operation, route)
    for status, codes in ENDPOINT_ERRORS.get(key, {}).items():
        errors[status] = tuple(dict.fromkeys(errors.get(status, ()) + codes))
    responses = operation.setdefault("responses", {})
    for status in sorted(errors):
        answer: dict[str, Any] = {
            "description": STATUS_DESCRIPTIONS[status],
            "content": {
                "application/json": {
                    "schema": ERROR_REF,
                    "examples": {
                        code: {"summary": code, "value": error_example(code)}
                        for code in errors[status]
                    },
                }
            },
        }
        if status == 429:
            answer["headers"] = {
                "Retry-After": {
                    "description": "Seconds to wait before the next request",
                    "schema": {"type": "integer"},
                }
            }
        responses[str(status)] = answer
    # Keep the answers in order: success first, then errors by status.
    operation["responses"] = dict(sorted(responses.items()))


def error_example(code: str) -> dict[str, Any]:
    detail = {"code": code, "message": MESSAGES[code]}
    if code in FIELDS:
        detail["field"] = FIELDS[code]
    return {"detail": detail}


def _add_answer_examples(operation: dict[str, Any], key: tuple[str, str]) -> None:
    responses = operation["responses"]
    examples = OPERATION_EXAMPLES.get(key, {})
    # A status the route does not declare (e.g. 200 for a repeated Idempotency-Key).
    for status in examples:
        if str(status) not in responses:
            first = next(r for s, r in responses.items() if s.startswith("2"))
            responses[str(status)] = {
                "description": "The same check again: this Idempotency-Key was "
                "already used with the same body",
                "content": {
                    "application/json": {
                        "schema": first["content"]["application/json"]["schema"]
                    }
                },
            }
    operation["responses"] = dict(sorted(responses.items()))
    for status, answer in operation["responses"].items():
        if not status.startswith("2"):
            continue
        if answer.get("description") == "Successful Response":
            answer["description"] = SUCCESS_DESCRIPTIONS.get(status, "OK")
        if key in FILE_RESPONSES:
            media_type, description = FILE_RESPONSES[key]
            answer["description"] = description
            schema: dict[str, Any] = {"type": "string"}
            if media_type != "text/csv":
                schema["format"] = "binary"
            answer["content"] = {media_type: {"schema": schema}}
            if int(status) in examples:
                answer["content"][media_type]["example"] = examples[int(status)]
            continue
        content = answer.get("content", {}).get("application/json")
        if content is None:
            continue
        if int(status) in examples:
            content["example"] = examples[int(status)]
            continue
        schema = content.get("schema", {})
        name = _schema_name(schema)
        if name in SCHEMA_EXAMPLES:
            example = SCHEMA_EXAMPLES[name]
            content["example"] = [example] if schema.get("type") == "array" else example


def _add_request_examples(operation: dict[str, Any], key: tuple[str, str]) -> None:
    content = (
        operation.get("requestBody", {}).get("content", {}).get("application/json")
    )
    if content is None:
        return
    if key in REQUEST_EXAMPLES:
        content["examples"] = REQUEST_EXAMPLES[key]
        return
    name = _schema_name(content.get("schema", {}))
    if name in SCHEMA_EXAMPLES:
        content["example"] = SCHEMA_EXAMPLES[name]


def _schema_name(schema: dict[str, Any]) -> str | None:
    """The component name of a schema, of an array of it, or of "it or null"."""
    if "items" in schema:
        schema = schema["items"]
    for option in schema.get("anyOf", [schema]):
        ref = option.get("$ref")
        if ref:
            return ref.rsplit("/", 1)[-1]
    return None
