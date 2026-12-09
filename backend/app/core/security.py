from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx
import jwt
from jwt import PyJWKClient, PyJWKClientError

from app.core.config import settings
from app.services.errors import AuthError, ConflictError

# Жобаның рөлдері маңыздылығы бойынша: бір пайдаланушыда екеуі болса — жоғарғысы
APP_ROLES = ("admin", "teacher", "student")


class AuthUnavailableError(Exception):
    pass


@dataclass(frozen=True)
class Identity:
    keycloak_id: str
    email: str
    full_name: str
    role: str | None


class KeycloakVerifier:
    def __init__(
        self,
        jwks_url: str | None = None,
        issuer: str | None = None,
        audience: str | None = None,
    ) -> None:
        self._jwks_url = jwks_url or settings.jwks_url
        self._issuer = issuer or settings.keycloak_issuer
        self._audience = audience or settings.keycloak_audience
        self._jwks = PyJWKClient(self._jwks_url, cache_keys=True)

    def verify(self, token: str) -> dict[str, Any]:
        try:
            key = self._jwks.get_signing_key_from_jwt(token).key
        except PyJWKClientError as exc:
            raise AuthUnavailableError("Keycloak кілтін алу мүмкін емес") from exc
        return jwt.decode(
            token,
            key=key,
            algorithms=["RS256"],
            issuer=self._issuer,
            audience=self._audience,
            options={"require": ["exp", "iat", "iss", "sub", "aud"]},
        )


def identity_from_claims(claims: dict[str, Any]) -> Identity:
    raw_roles = set(claims.get("realm_access", {}).get("roles") or [])
    role = next((r for r in APP_ROLES if r in raw_roles), None)
    sub = str(claims["sub"])
    email = (
        claims.get("email")
        or claims.get("preferred_username")
        or f"{sub}@keycloak.local"
    )
    full_name = claims.get("name") or email.split("@")[0]
    return Identity(
        keycloak_id=sub,
        email=str(email),
        full_name=str(full_name),
        role=role,
    )


class KeycloakAuthClient:
    """Swagger-дегі кіру/тіркелу сұраныстарын Keycloak-қа бағыттайды."""

    def login(self, username: str, password: str) -> dict[str, Any]:
        token_url = (
            f"{settings.keycloak_internal_url}"
            f"/realms/{settings.keycloak_realm}/protocol/openid-connect/token"
        )
        try:
            response = httpx.post(
                token_url,
                data={
                    "grant_type": "password",
                    "client_id": settings.keycloak_client_id,
                    "username": username,
                    "password": password,
                },
                timeout=10.0,
            )
        except httpx.HTTPError as exc:
            raise AuthUnavailableError("Keycloak қолжетімсіз") from exc

        if response.status_code in (400, 401):
            err_code = ""
            try:
                err_code = str(response.json().get("error", ""))
            except ValueError:
                pass
            if err_code in ("invalid_client", "unauthorized_client"):
                raise AuthUnavailableError(
                    "Keycloak client_id қате бапталған "
                    "(KEYCLOAK_CLIENT_ID=quizai-web болуы керек)"
                )
            raise AuthError("Email немесе құпиясөз қате")
        if response.status_code >= 500:
            raise AuthUnavailableError("Keycloak сервер қатесі")
        try:
            data = response.json()
            access_token = data["access_token"]
        except (ValueError, KeyError) as exc:
            raise AuthUnavailableError("Keycloak жауабы жарамсыз") from exc

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": data.get("expires_in"),
        }

    def _admin_token(self) -> str:
        if not settings.KC_BOOTSTRAP_ADMIN_PASSWORD:
            raise AuthUnavailableError(
                "Тіркелу үшін .env файлында KC_BOOTSTRAP_ADMIN_PASSWORD көрсетіңіз"
            )
        url = (
            f"{settings.keycloak_internal_url}"
            "/realms/master/protocol/openid-connect/token"
        )
        try:
            response = httpx.post(
                url,
                data={
                    "grant_type": "password",
                    "client_id": "admin-cli",
                    "username": settings.KC_BOOTSTRAP_ADMIN_USERNAME,
                    "password": settings.KC_BOOTSTRAP_ADMIN_PASSWORD,
                },
                timeout=10.0,
            )
            response.raise_for_status()
            return str(response.json()["access_token"])
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise AuthUnavailableError(
                "Keycloak админ токенін алу мүмкін емес"
            ) from exc

    def register(self, *, email: str, full_name: str, password: str) -> str:
        admin_token = self._admin_token()
        first_name, _, last_name = full_name.strip().partition(" ")
        url = (
            f"{settings.keycloak_internal_url}"
            f"/admin/realms/{settings.keycloak_realm}/users"
        )
        try:
            response = httpx.post(
                url,
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "username": email,
                    "email": email,
                    "firstName": first_name,
                    "lastName": last_name or first_name,
                    "enabled": True,
                    "emailVerified": True,
                    "credentials": [
                        {
                            "type": "password",
                            "value": password,
                            "temporary": False,
                        }
                    ],
                },
                timeout=10.0,
            )
        except httpx.HTTPError as exc:
            raise AuthUnavailableError("Keycloak қолжетімсіз") from exc

        if response.status_code == 409:
            raise ConflictError("Бұл email бұрын тіркелген")
        if response.status_code != 201:
            raise AuthUnavailableError(
                f"Keycloak тіркелу қатесі (HTTP {response.status_code})"
            )

        location = response.headers.get("location", "")
        keycloak_id = location.rstrip("/").rsplit("/", 1)[-1]
        if not keycloak_id:
            raise AuthUnavailableError("Keycloak пайдаланушы ID-ін қайтармады")
        return keycloak_id
