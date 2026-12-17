import contextlib
import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.exc import OperationalError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.adapters import bmf, firmenbuch, gisa, hfu, vies
from app.api_docs import (
    DOCS_URL,
    OPENAPI_URL,
    PUBLIC_PATHS,
    install as install_api_docs,
)
from app.api_tokens.router import router as api_tokens_router
from app.adapters.fake import check_adapter_settings
from app.auth import AuthenticatedUser, get_current_user, require_business_role
from app.bmf.background import bmf_import_schedule
from app.bmf.router import router as bmf_admin_router
from app.checks.overall import DISCLAIMER, Rules
from app.financials.indicator import Thresholds
from app.financials.source import check_source_setting
from app.checks.api import router as check_api_router
from app.checks.router import router as runs_router
from app.checks.runs import close_stale_runs_at_startup
from app.checks.history import router as history_router
from app.checks.licences import router as trades_router
from app.checks.notes import router as notes_router
from app.db.session import SessionLocal
from app.errors import api_error, error_body
from app.i18n import (
    language_from_header,
    reset_language,
    set_language,
    translate,
    translate_answer,
)
from app.organization.data import retention_schedule
from app.monitoring.router import router as monitoring_router
from app.monitoring.logging_setup import configure_logging
from app.monitoring.request_log import request_logging
from app.monitoring.alerts import source_alert_schedule
from app.organization.router import router as organization_router
from app.platform.router import router as platform_admin_router
from app.partners.name_search import router as register_search_router
from app.partners.router import router as partners_router
from app.registration.router import router as registration_router
from app.reports.router import router as reports_router
from app.security.background import security_event_sync
from app.security.router import router as security_router
from app.users.router import router as users_router

logger = logging.getLogger(__name__)

# Every external source; their {SOURCE}_ADAPTER settings are checked at startup.
SOURCES = (vies.SOURCE, bmf.SOURCE, hfu.SOURCE, firmenbuch.SOURCE, gisa.SOURCE)


@contextlib.asynccontextmanager
async def lifespan(app_: FastAPI) -> AsyncIterator[None]:
    # Stops the start on a wrong {SOURCE}_ADAPTER value instead of failing every check.
    configure_logging()
    check_adapter_settings(SOURCES)
    # The same for a wrong OVERALL_LEVEL_* value (S5.2).
    Rules.from_env()
    # And for the financial risk indicator (S8.2): source and thresholds.
    check_source_setting()
    Thresholds.from_env()
    if not firmenbuch.is_enabled():
        logger.warning(
            "Firmenbuch: FIRMENBUCH_API_KEY is not set, so check runs leave the "
            "Firmenbuch out (docs/firmenbuch.md)."
        )
    if not gisa.is_enabled():
        logger.warning(
            "GISA: GISA_API_KEY is not set, so check runs leave GISA out (docs/gisa.md)."
        )
    # Runs left "running" by a stopped process are closed as incomplete (T5.1.5).
    await run_in_threadpool(close_stale_runs_at_startup, SessionLocal)
    # Retention (S6.5): checks older than EVIDENCE_RETENTION_YEARS are deleted daily.
    async with (
        security_event_sync(app_),
        bmf_import_schedule(),
        retention_schedule(),
        source_alert_schedule(),
    ):
        yield


# T9.4.3: the API documentation shows the same disclaimer as the result screen and the PDF.
API_DESCRIPTION = f"""Checks business partners against official registers and lists.

**Getting started:** get an access token with an API token (client credentials), start
a check with `POST /api/v1/checks` and poll `GET /api/v1/checks/{{check_id}}` until its
status is `complete` or `incomplete`. Step by step: `docs/developer-guide.md`.

**Errors:** every error has the body
`{{"detail": {{"code": "...", "message": "...", "field": "..."}}}}`. Programs react to
`code`; `message` is for people. Each endpoint lists its codes below.

**Versions:** breaking changes come only with a new path (`/api/v2`); within `/api/v1`
fields and endpoints are only added, so ignore fields you do not know
(`docs/api-versioning.md`).

**Disclaimer:** {DISCLAIMER}

**Haftungsausschluss:** {translate(DISCLAIMER, "de")}

Imprint, privacy notice and terms of use: `/imprint`, `/privacy` and `/terms` in the web app.
"""

app = FastAPI(
    title="BizPartnerCheck API",
    version="1.0.0",
    description=API_DESCRIPTION,
    lifespan=lifespan,
    # Under /api, so the staging proxy (infra/Caddyfile) passes them to the backend.
    openapi_url=OPENAPI_URL,
    docs_url=DOCS_URL,
    swagger_ui_oauth2_redirect_url=f"{DOCS_URL}/oauth2-redirect",
    redoc_url=None,
)
# Error responses and examples for every endpoint (SCRUM-215, app/api_docs).
install_api_docs(app)

REQUEST_PARTS = {"body", "path", "query", "header", "cookie"}
API_PREFIX = "/api/v1"
# The API documentation and the registration work without a token.
PUBLIC_API_PATHS = PUBLIC_PATHS | {f"{DOCS_URL}/oauth2-redirect"}


@app.middleware("http")
async def require_bearer_token(request: Request, call_next):
    """No token, no API: 401 before routing, so unknown paths, wrong methods and broken
    request bodies reveal nothing to callers who are not signed in.
    The token itself is checked by get_current_user on every route."""
    path = request.url.path
    if (
        (path == API_PREFIX or path.startswith(API_PREFIX + "/"))
        and path not in PUBLIC_API_PATHS
        and request.method != "OPTIONS"
    ):
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            return JSONResponse(
                status_code=401,
                content=error_body("not_authenticated", "Please sign in."),
                headers={"WWW-Authenticate": "Bearer"},
            )
    return await call_next(request)


@app.middleware("http")
async def answer_in_language(request: Request, call_next):
    """S9.2: the language of the request (Accept-Language) for everything people read.

    Added after require_bearer_token, so it wraps it: also the 401 above and every
    error is translated.
    Evidence records stay as stored: their hash covers the English text."""
    language = language_from_header(request.headers.get("accept-language"))
    token = set_language(language)
    try:
        response = await call_next(request)
    finally:
        reset_language(token)
    if (
        language == "en"
        or "/evidence" in request.url.path
        # The API documentation stays as written (its text fields are not answers).
        or request.url.path == OPENAPI_URL
        or not response.headers.get("content-type", "").startswith("application/json")
    ):
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    if data is not None:
        body = json.dumps(translate_answer(data, language), ensure_ascii=False).encode()
    headers = {
        k: v for k, v in response.headers.items() if k.lower() != "content-length"
    }
    headers["content-language"] = language
    return Response(
        content=body,
        status_code=response.status_code,
        headers=headers,
        media_type=response.media_type,
    )


# Registered last, so it runs first and wraps everything above: requests refused with
# 401 by require_bearer_token are logged and get an X-Correlation-ID too (SCRUM-240).
app.middleware("http")(request_logging)


@app.exception_handler(StarletteHTTPException)
def http_error(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """404, 405 and our own errors all use the uniform error format."""
    if isinstance(exc.detail, dict):
        content = {"detail": exc.detail}
    else:
        codes = {404: "not_found", 405: "method_not_allowed"}
        code = codes.get(exc.status_code, f"http_{exc.status_code}")
        content = error_body(code, str(exc.detail))
    return JSONResponse(
        status_code=exc.status_code, content=content, headers=exc.headers
    )


@app.exception_handler(RequestValidationError)
def invalid_request(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Missing or wrongly typed fields use the same error format as all other errors."""
    first = exc.errors()[0] if exc.errors() else {}
    # loc looks like ("body", "vat_number") or ("path", "partner_id");
    # numbers are positions, not field names.
    location = [
        part
        for part in first.get("loc", ())
        if isinstance(part, str) and part not in REQUEST_PARTS
    ]
    field = ".".join(location) or None
    reason = first.get("msg", "Invalid request.")
    message = f"{field}: {reason}" if field else reason
    return JSONResponse(
        status_code=422, content=error_body("invalid_request", message, field)
    )


@app.exception_handler(OperationalError)
def database_unavailable(_request: Request, _exc: OperationalError) -> JSONResponse:
    """The database cannot be reached: answer quickly with a clear message."""
    return JSONResponse(
        status_code=503,
        content=error_body(
            "database_unavailable",
            "The database is not available. Please try again in a moment.",
        ),
    )


# Everything under /api/v1 needs a valid sign-in token (secure by default:
# new routers added here are protected automatically).
api = APIRouter(prefix="/api/v1", dependencies=[Depends(get_current_user)])
api.include_router(partners_router, dependencies=[Depends(require_business_role)])
api.include_router(organization_router)
api.include_router(security_router)
api.include_router(bmf_admin_router)
api.include_router(runs_router, dependencies=[Depends(require_business_role)])
api.include_router(check_api_router, dependencies=[Depends(require_business_role)])
api.include_router(trades_router, dependencies=[Depends(require_business_role)])
api.include_router(
    register_search_router, dependencies=[Depends(require_business_role)]
)
api.include_router(history_router, dependencies=[Depends(require_business_role)])
# Notes: everyone with a business role reads, reviewers cannot add (S6.4).
api.include_router(notes_router, dependencies=[Depends(require_business_role)])
api.include_router(reports_router, dependencies=[Depends(require_business_role)])
api.include_router(users_router)
api.include_router(api_tokens_router)
api.include_router(platform_admin_router)
api.include_router(monitoring_router)


@api.get("/me", tags=["account"])
def me(user: AuthenticatedUser) -> dict[str, str | None | list[str]]:
    """The signed-in user, as seen by the API (roles decide which pages the app shows)."""
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "roles": sorted(user.roles),
    }


app.include_router(api)
app.include_router(registration_router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """`{"status": "ok"}` while the API process runs (for monitoring; no token needed)."""
    return {"status": "ok"}


@app.get(
    "/ready",
    tags=["system"],
    summary="Check database readiness",
    description="Check whether the application can reach and query its database.",
)
def ready() -> dict[str, str]:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise api_error(
            503,
            "database_unavailable",
            "The database is not available. Please try again in a moment.",
        ) from exc
    return {"status": "ready"}
