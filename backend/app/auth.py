"""Who is calling? Check the access token from Keycloak on every API request.

The web app signs the user in at Keycloak (OpenID Connect) and sends the access token
with every request:

    Authorization: Bearer <JWT>

We check the token ourselves, without asking Keycloak each time:

- signature: made by Keycloak's key (public keys from the JWKS URL, cached)
- issuer: our Keycloak realm
- audience: this API ("bizpartnercheck-api")
- expiry: not expired (30 s tolerance for clocks that differ a little)

Any problem gives 401 in the uniform error format. If Keycloak's keys cannot be
loaded, we answer 503: the token may be fine, we just cannot check it right now.

Details: docs/authentication.md
"""

import os
import uuid
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.errors import error_body

DEFAULT_ISSUER = "http://localhost:8080/realms/bizpartnercheck"
DEFAULT_AUDIENCE = "bizpartnercheck-api"
ALGORITHMS = ["RS256"]
LEEWAY_SECONDS = 30


ORG_ADMIN_ROLE = "org-admin"
# Runs the platform for all customers (e.g. data source imports); not a customer role.
PLATFORM_ADMIN_ROLE = "platform-admin"

# Keycloak clients of API tokens are named "api-token-<id>" (SCRUM-57, app/api_tokens).
API_TOKEN_CLIENT_PREFIX = "api-token-"


def api_token_id_from_client(client_id: object) -> uuid.UUID | None:
    """The token ID in a client ID like "api-token-<uuid>", or None."""
    if not isinstance(client_id, str) or not client_id.startswith(
        API_TOKEN_CLIENT_PREFIX
    ):
        return None
    try:
        return uuid.UUID(client_id.removeprefix(API_TOKEN_CLIENT_PREFIX))
    except ValueError:
        return None


@dataclass(frozen=True)
class CurrentUser:
    id: str  # Keycloak user ID ("sub"), stable even if the e-mail changes
    email: str | None
    name: str | None
    organization_id: uuid.UUID | None = None
    roles: frozenset[str] = frozenset()  # Keycloak realm roles, e.g. "org-admin"
    # Set when software calls with an API token (SCRUM-57) instead of a person; taken
    # from the Keycloak client ID ("azp": "api-token-<id>").
    api_token_id: uuid.UUID | None = None


class TokenError(Exception):
    """The token is missing, broken, expired or not for us."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class AuthUnavailable(Exception):
    """Keycloak's public keys could not be loaded."""


# Finds the public key for a token (looks at the "kid" in the token header).
KeyResolver = Callable[[str], Any]


class TokenVerifier:
    def __init__(self, issuer: str, audience: str, resolve_key: KeyResolver) -> None:
        self.issuer = issuer
        self.audience = audience
        self._resolve_key = resolve_key

    def verify(self, token: str) -> CurrentUser:
        try:
            key = self._resolve_key(token)
        except jwt.PyJWKClientConnectionError as exc:
            raise AuthUnavailable() from exc
        except (jwt.PyJWKClientError, jwt.InvalidTokenError) as exc:
            raise TokenError(
                "invalid_token", "The sign-in token is not valid."
            ) from exc
        except (jwt.PyJWTError, ValueError) as exc:
            # Keycloak answered, but not with a usable key set (empty, HTML, wrong key type).
            raise AuthUnavailable() from exc

        api_token_id = None
        try:
            try:
                claims = jwt.decode(
                    token,
                    key,
                    algorithms=ALGORITHMS,
                    audience=self.audience,
                    issuer=self.issuer,
                    leeway=LEEWAY_SECONDS,
                    options={"require": ["exp", "iat", "iss", "aud", "sub"]},
                )
            except (jwt.InvalidAudienceError, jwt.MissingRequiredClaimError) as exc:
                # API tokens (SCRUM-57): Keycloak does not let our service account add an
                # audience to the clients it creates, so their access tokens are not
                # addressed to this API. They are accepted only from clients this API
                # created ("api-token-<id>"); get_current_user then looks the ID up in
                # the api_tokens table and refuses unknown, revoked and expired ones.
                claims = jwt.decode(
                    token,
                    key,
                    algorithms=ALGORITHMS,
                    issuer=self.issuer,
                    leeway=LEEWAY_SECONDS,
                    options={
                        "require": ["exp", "iat", "iss", "sub"],
                        "verify_aud": False,
                    },
                )
                api_token_id = api_token_id_from_client(claims.get("azp"))
                if api_token_id is None:
                    raise exc
        except jwt.InvalidKeyError as exc:
            # The key from Keycloak cannot be used for RS256 (wrong key type).
            raise AuthUnavailable() from exc
        except jwt.ExpiredSignatureError as exc:
            raise TokenError(
                "token_expired", "Your session has expired. Please sign in again."
            ) from exc
        except jwt.InvalidTokenError as exc:
            raise TokenError(
                "invalid_token", "The sign-in token is not valid."
            ) from exc

        # Keycloak marks access tokens with typ "Bearer"; ID or refresh tokens are not accepted.
        if claims.get("typ", "Bearer") != "Bearer":
            raise TokenError("invalid_token", "The sign-in token is not valid.")

        realm_access = claims.get("realm_access")
        roles = realm_access.get("roles") if isinstance(realm_access, dict) else None
        if not isinstance(roles, list):
            roles = []  # anything else is not from our Keycloak: no roles
        organization_claim = claims.get("organization_id")
        organization_id = None
        if organization_claim is not None:
            if not isinstance(organization_claim, str):
                raise TokenError("invalid_token", "The sign-in token is not valid.")
            try:
                organization_id = uuid.UUID(organization_claim)
            except ValueError as exc:
                raise TokenError(
                    "invalid_token", "The sign-in token is not valid."
                ) from exc
        # Any token from an API token client counts as one, also if it is addressed to
        # this API, so a revoked token can never pass as a person.
        api_token_id = api_token_id or api_token_id_from_client(claims.get("azp"))
        if api_token_id is not None:
            # The organisation of an API token comes from the api_tokens table only.
            organization_id = None
        return CurrentUser(
            id=claims["sub"],
            email=claims.get("email"),
            name=claims.get("name") or claims.get("preferred_username"),
            organization_id=organization_id,
            roles=frozenset(role for role in roles if isinstance(role, str)),
            api_token_id=api_token_id,
        )


def jwks_key_resolver(jwks_url: str) -> KeyResolver:
    # Keys are cached for 10 minutes; an unknown "kid" (Keycloak rotated its key)
    # makes the client load the key set again.
    client = jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=600, timeout=5)

    def resolve(token: str) -> Any:
        return client.get_signing_key_from_jwt(token).key

    return resolve


@lru_cache
def get_token_verifier() -> TokenVerifier:
    """FastAPI dependency. Settings come from environment variables (see .env.example)."""
    issuer = os.environ.get("OIDC_ISSUER") or DEFAULT_ISSUER
    audience = os.environ.get("OIDC_AUDIENCE") or DEFAULT_AUDIENCE
    # Inside Docker the API may reach Keycloak under another host name than the browser.
    jwks_url = (
        os.environ.get("OIDC_JWKS_URL") or f"{issuer}/protocol/openid-connect/certs"
    )
    return TokenVerifier(issuer, audience, jwks_key_resolver(jwks_url))


def _unauthorized(code: str, message: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        detail=error_body(code, message)["detail"],
        headers={"WWW-Authenticate": "Bearer"},
    )


_bearer = HTTPBearer(auto_error=False)


# "Last used" of an API token is written at most once a minute, not on every request.
LAST_USED_PRECISION = timedelta(minutes=1)
# Requests one API token may send per minute (SCRUM-54); API_TOKEN_RATE_LIMIT changes it.
DEFAULT_API_TOKEN_RATE_LIMIT = 60


class RateLimited(Exception):
    """An API token sent more requests this minute than it may."""

    def __init__(self, retry_after: int) -> None:
        super().__init__("rate_limited")
        self.retry_after = retry_after


def api_token_rate_limit() -> int:
    """Requests per minute and API token; 0 or less switches the limit off."""
    try:
        return int(os.environ.get("API_TOKEN_RATE_LIMIT", DEFAULT_API_TOKEN_RATE_LIMIT))
    except ValueError:
        return DEFAULT_API_TOKEN_RATE_LIMIT


def _count_request(db: Session, token_id: uuid.UUID, now: datetime) -> None:
    """Count the request in the token's current minute; RateLimited above the limit.

    A fixed one-minute window in Postgres: every API process sees the same count,
    without Redis. Old windows of the token are removed on the way.
    """
    from app.db.models import ApiTokenUsage

    limit = api_token_rate_limit()
    if limit <= 0:
        return
    window = now.replace(second=0, microsecond=0)
    db.execute(
        delete(ApiTokenUsage).where(
            ApiTokenUsage.token_id == token_id, ApiTokenUsage.window_start < window
        )
    )
    count = db.scalar(
        insert(ApiTokenUsage)
        .values(token_id=token_id, window_start=window, count=1)
        .on_conflict_do_update(
            index_elements=[ApiTokenUsage.token_id, ApiTokenUsage.window_start],
            set_={"count": ApiTokenUsage.count + 1},
        )
        .returning(ApiTokenUsage.count)
    )
    if count is not None and count > limit:
        db.commit()
        retry_after = 60 - now.second
        raise RateLimited(max(retry_after, 1))


def _check_api_token(db: Session, user: CurrentUser) -> CurrentUser:
    """An API token is refused at once when it is revoked or expired (SCRUM-57).

    Keycloak may have issued the access token a moment before the revocation; the
    signature alone cannot tell, so the API looks the token up on every request.
    """
    # Imported here: the models import nothing from this module, but keep auth light.
    from app.db.models import ApiToken

    token = db.get(ApiToken, user.api_token_id)
    if token is None:
        raise TokenError("token_revoked", "This API token is not valid.")
    if token.revoked_at is not None:
        raise TokenError("token_revoked", "This API token has been revoked.")
    now = datetime.now(UTC)
    if token.expires_at <= now:
        raise TokenError("token_expired", "This API token has expired.")
    _count_request(db, token.id, now)
    if token.last_used_at is None or now - token.last_used_at >= LAST_USED_PRECISION:
        token.last_used_at = now
    db.commit()
    # Check runs and the security log show the token's name instead of the
    # technical name of its Keycloak service account.
    return replace(
        user,
        name=f"API token: {token.name}",
        email=None,
        organization_id=token.organization_id,
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    verifier: Annotated[TokenVerifier, Depends(get_token_verifier)],
    db: Annotated[Session, Depends(get_db)],
) -> CurrentUser:
    """FastAPI dependency: the signed-in user (or API token), or 401."""
    if credentials is None or not credentials.credentials:
        raise _unauthorized("not_authenticated", "Please sign in.")
    try:
        user = verifier.verify(credentials.credentials)
        if user.api_token_id is not None:
            user = _check_api_token(db, user)
        return user
    except TokenError as exc:
        raise _unauthorized(exc.code, exc.message) from exc
    except RateLimited as exc:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error_body(
                "rate_limited",
                "Too many requests with this API token. "
                f"Please wait {exc.retry_after} seconds.",
            )["detail"],
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc
    except AuthUnavailable as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=error_body(
                "auth_unavailable",
                "Sign-in cannot be checked right now. Please try again in a moment.",
            )["detail"],
        ) from exc


AuthenticatedUser = Annotated[CurrentUser, Depends(get_current_user)]


def require_role(role: str, message: str) -> Callable[[CurrentUser], CurrentUser]:
    """FastAPI dependency factory: the signed-in user must have `role`, otherwise 403."""

    def check(user: AuthenticatedUser) -> CurrentUser:
        if role not in user.roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                detail=error_body("forbidden", message)["detail"],
            )
        return user

    return check


OrgAdmin = Annotated[
    CurrentUser,
    Depends(require_role(ORG_ADMIN_ROLE, "Only organisation admins can do this.")),
]

PlatformAdmin = Annotated[
    CurrentUser,
    Depends(require_role(PLATFORM_ADMIN_ROLE, "Only platform admins can do this.")),
]


def require_business_role(request: Request, user: AuthenticatedUser) -> CurrentUser:
    """Checker may change partners/run checks; Reviewer is read-only.

    Organisation admins can manage both. Enforcement is on the backend, not UI.
    """
    can_write = {"org-admin", "checker"}
    can_read = can_write | {"reviewer"}
    allowed = can_read if request.method in ("GET", "HEAD") else can_write
    if not (user.roles & allowed):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail=error_body("forbidden", "You do not have permission to do this.")[
                "detail"
            ],
        )
    return user
