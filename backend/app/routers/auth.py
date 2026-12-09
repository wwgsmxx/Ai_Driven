from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, get_keycloak_auth_client
from app.core.security import AuthUnavailableError, Identity, KeycloakAuthClient
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import AuthConfigResponse, RegisterRequest, TokenResponse
from app.schemas.user import UserRead

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get(
    "/config",
    response_model=AuthConfigResponse,
    summary="Фронтендке арналған Keycloak OIDC ашық баптаулары",
)
def auth_config() -> AuthConfigResponse:
    return AuthConfigResponse(
        url=settings.keycloak_base_url,
        realm=settings.keycloak_realm,
        clientId=settings.keycloak_client_id,
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Жаңа пайдаланушы тіркеу (Keycloak арқылы, әдепкі рөл — student)",
)
def register(
    data: RegisterRequest,
    kc: Annotated[KeycloakAuthClient, Depends(get_keycloak_auth_client)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    try:
        keycloak_id = kc.register(
            email=str(data.email),
            full_name=data.full_name,
            password=data.password,
        )
    except AuthUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    identity = Identity(
        keycloak_id=keycloak_id,
        email=str(data.email),
        full_name=data.full_name,
        role="student",
    )
    return UserRepository(db).sync(identity, "student")


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Email және құпиясөзбен кіру (Keycloak RS256 токенін қайтарады)",
)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    kc: Annotated[KeycloakAuthClient, Depends(get_keycloak_auth_client)],
) -> TokenResponse:
    try:
        token_data = kc.login(username=form.username, password=form.password)
    except AuthUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return TokenResponse(**token_data)


@router.get("/me", response_model=UserRead)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user
