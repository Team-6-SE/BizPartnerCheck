"""Create and delete the Keycloak clients behind API tokens (SCRUM-57).

Every API token is its own confidential Keycloak client "api-token-<id>" that may only
use the client credentials flow. Its service account gets one realm role: "checker" or
"reviewer". The API recognises its access tokens by the client ID ("azp") and takes the
organisation and the status (revoked, expired) from the api_tokens table (app/auth.py).

The API talks to Keycloak with the same service account as registration and user
management (bizpartnercheck-registration). Creating clients needs its realm-management
role "manage-clients" (see docs/api-tokens.md).
"""

import logging
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated, Any

import httpx2 as httpx
from fastapi import Depends, status

from app.errors import api_error
from app.security.keycloak_registration import (
    KeycloakRegistrationClient,
    KeycloakRegistrationError,
)

# Access tokens of API clients live 5 minutes; the software asks for a new one with
# its client ID and secret.
ACCESS_TOKEN_LIFESPAN_SECONDS = 300

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CreatedClient:
    keycloak_uuid: str  # Keycloak's internal ID, needed to delete the client
    secret: str


def _unavailable() -> Exception:
    return api_error(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "token_service_unavailable",
        "API tokens cannot be managed right now. Please try again in a moment.",
    )


def client_representation(
    client_id: str, name: str, organization_id: uuid.UUID, token_id: uuid.UUID
) -> dict[str, Any]:
    """The Keycloak client for one API token: client credentials only, no browser login.

    No protocol mappers: Keycloak refuses them to our service account (403). The API
    recognises the client by its ID ("azp" in the access token) instead and looks up
    organisation and status in its own table (app/auth.py).
    """
    return {
        "clientId": client_id,
        "name": f"API token: {name}",
        "description": f"BizPartnerCheck API token {token_id} of organisation {organization_id}",
        "enabled": True,
        "protocol": "openid-connect",
        "publicClient": False,
        "clientAuthenticatorType": "client-secret",
        "serviceAccountsEnabled": True,
        "standardFlowEnabled": False,
        "implicitFlowEnabled": False,
        "directAccessGrantsEnabled": False,
        "attributes": {"access.token.lifespan": str(ACCESS_TOKEN_LIFESPAN_SECONDS)},
    }


class KeycloakTokenClients:
    def __init__(self) -> None:
        self._client = KeycloakRegistrationClient()

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        ok: tuple[int, ...] = (200, 201, 204),
        **kwargs: Any,
    ) -> httpx.Response:
        try:
            response = self._client.http.request(
                method,
                f"{self._client.admin_url}{path}",
                headers=self._client._headers(),
                **kwargs,
            )
        except (httpx.HTTPError, KeycloakRegistrationError) as exc:
            logger.warning("Keycloak %s %s failed: %s", method, path, exc)
            raise _unavailable() from exc
        if response.status_code not in ok:
            # Keycloak's error text (e.g. a missing admin role) helps the operator; it
            # never contains the client secret, which is only in a successful answer.
            logger.warning(
                "Keycloak %s %s answered %s: %s",
                method,
                path,
                response.status_code,
                response.text[:500],
            )
            raise _unavailable()
        return response

    def create(
        self,
        *,
        client_id: str,
        name: str,
        organization_id: uuid.UUID,
        token_id: uuid.UUID,
        role: str,
    ) -> CreatedClient:
        """Create the client, give its service account `role` and return the secret.

        If any step fails, the half-made client is deleted again.
        """
        response = self._request(
            "POST",
            "/clients",
            json=client_representation(client_id, name, organization_id, token_id),
        )
        location = response.headers.get("Location", "")
        keycloak_uuid = location.rstrip("/").rsplit("/", 1)[-1]
        if not keycloak_uuid:
            raise _unavailable()
        try:
            secret = self._request(
                "GET", f"/clients/{keycloak_uuid}/client-secret"
            ).json()["value"]
            service_user = self._request(
                "GET", f"/clients/{keycloak_uuid}/service-account-user"
            ).json()["id"]
            role_representation = self._request("GET", f"/roles/{role}").json()
            self._request(
                "POST",
                f"/users/{service_user}/role-mappings/realm",
                json=[role_representation],
            )
            if not isinstance(secret, str) or not secret:
                raise _unavailable()
        except Exception:
            self.delete_quietly(keycloak_uuid)
            raise
        return CreatedClient(keycloak_uuid=keycloak_uuid, secret=secret)

    def delete_quietly(self, keycloak_uuid: str) -> None:
        # Clean-up must not hide the original error or undo a revocation that worked.
        try:
            self.delete(keycloak_uuid)
        except Exception:  # noqa: BLE001
            pass

    def delete(self, keycloak_uuid: str) -> None:
        """Delete the client; an already deleted client counts as deleted."""
        self._request("DELETE", f"/clients/{keycloak_uuid}", ok=(204, 404))


def get_token_clients() -> Iterator[KeycloakTokenClients]:
    clients = KeycloakTokenClients()
    try:
        yield clients
    finally:
        clients.close()


TokenClients = Annotated[KeycloakTokenClients, Depends(get_token_clients)]
