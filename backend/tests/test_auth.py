import time

from app.core.deps import get_keycloak_auth_client, get_token_verifier
from app.core.security import AuthUnavailableError
from app.models.user import User
from app.services.errors import AuthError, ConflictError


def test_missing_token_returns_401(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/quizzes").status_code == 401


def test_garbage_token_returns_401(client, bearer):
    r = client.get("/api/auth/me", headers=bearer("not-a-jwt"))
    assert r.status_code == 401


def test_expired_token_returns_401(client, make_token, bearer):
    token = make_token(exp=int(time.time()) - 10)
    assert client.get("/api/auth/me", headers=bearer(token)).status_code == 401


def test_wrong_issuer_and_audience_return_401(client, make_token, bearer):
    bad_iss = make_token(iss="http://evil.local/realms/quizai")
    bad_aud = make_token(aud="other-api")
    assert client.get("/api/auth/me", headers=bearer(bad_iss)).status_code == 401
    assert client.get("/api/auth/me", headers=bearer(bad_aud)).status_code == 401


def test_wrong_signing_key_returns_401(client, make_wrong_key_token, bearer):
    bad_key_token = make_wrong_key_token()
    assert client.get("/api/auth/me", headers=bearer(bad_key_token)).status_code == 401


def test_token_without_app_role_returns_403(client, make_token, bearer):
    token = make_token(roles=("default-roles-quizai",))
    assert client.get("/api/auth/me", headers=bearer(token)).status_code == 403


def test_first_login_creates_user_and_syncs_role(client, make_token, bearer):
    token = make_token(
        sub="kc-1",
        email="aru@demo.kz",
        roles=("student", "teacher"),
    )
    r = client.get("/api/auth/me", headers=bearer(token))
    assert r.status_code == 200
    assert r.json()["email"] == "aru@demo.kz"
    assert r.json()["role"] == "teacher"  # APP_ROLES тәртібі бойынша жоғарғысы


def test_legacy_seed_user_linked_on_first_login(client, db, make_token, bearer):
    legacy = User(
        keycloak_id="legacy-1",
        email="teacher@demo.kz",
        full_name="Old Name",
        role="student",
    )
    db.add(legacy)
    db.commit()
    db.refresh(legacy)
    legacy_id = legacy.id

    token = make_token(
        sub="kc-real-uuid-123",
        email="teacher@demo.kz",
        roles=("teacher",),
    )
    r = client.get("/api/auth/me", headers=bearer(token))
    assert r.status_code == 200
    assert r.json()["id"] == legacy_id
    assert r.json()["role"] == "teacher"

    db.refresh(legacy)
    assert legacy.keycloak_id == "kc-real-uuid-123"


def test_student_cannot_create_quiz_or_list_users(client, make_token, bearer):
    student_headers = bearer(
        make_token(sub="kc-s", email="s@demo.kz", roles=("student",))
    )
    assert (
        client.post(
            "/api/quizzes",
            json={"title": "Алгебра", "topic": "Математика"},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert client.get("/api/users", headers=student_headers).status_code == 403


def test_teacher_cannot_modify_foreign_quiz_or_list_users(client, make_token, bearer):
    t1_headers = bearer(make_token(sub="kc-t1", email="t1@demo.kz", roles=("teacher",)))
    t2_headers = bearer(make_token(sub="kc-t2", email="t2@demo.kz", roles=("teacher",)))

    created = client.post(
        "/api/quizzes",
        json={"title": "Алгебра", "topic": "Математика"},
        headers=t1_headers,
    )
    assert created.status_code == 201
    quiz_id = created.json()["id"]

    # Бөтен мұғалім өзгерте/өшіре алмайды -> 403
    assert (
        client.patch(
            f"/api/quizzes/{quiz_id}",
            json={"title": "Hack"},
            headers=t2_headers,
        ).status_code
        == 403
    )
    assert client.get("/api/users", headers=t1_headers).status_code == 403


def test_keycloak_unavailable_returns_503(client, make_token, bearer):
    class _UnavailableVerifier:
        def verify(self, token: str):
            raise AuthUnavailableError("Keycloak кілтін алу мүмкін емес")

    client.app.dependency_overrides[get_token_verifier] = _UnavailableVerifier
    r = client.get("/api/auth/me", headers=bearer(make_token()))
    assert r.status_code == 503


def test_swagger_login_via_keycloak(client, make_token):
    token = make_token(sub="kc-t1", email="teacher@demo.kz", roles=("teacher",))

    class _FakeKCAuth:
        def login(self, username: str, password: str):
            if username == "teacher@demo.kz" and password == "demo-pass-123":
                return {
                    "access_token": token,
                    "token_type": "bearer",
                    "expires_in": 300,
                }
            raise AuthError("Email немесе құпиясөз қате")

    client.app.dependency_overrides[get_keycloak_auth_client] = _FakeKCAuth

    ok = client.post(
        "/api/auth/login",
        data={"username": "teacher@demo.kz", "password": "demo-pass-123"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"] == token

    bad = client.post(
        "/api/auth/login",
        data={"username": "teacher@demo.kz", "password": "wrong"},
    )
    assert bad.status_code == 401


def test_swagger_register_via_keycloak_blocks_mass_assignment(client):
    created_emails: set[str] = set()

    class _FakeKCAuth:
        def register(self, *, email: str, full_name: str, password: str) -> str:
            if email in created_emails:
                raise ConflictError("Бұл email бұрын тіркелген")
            created_emails.add(email)
            return f"kc-{email}"

    client.app.dependency_overrides[get_keycloak_auth_client] = _FakeKCAuth

    # Сәтті тіркелу -> 201, әдепкі рөл student, пароль жауапта жоқ
    res = client.post(
        "/api/auth/register",
        json={
            "email": "new@demo.kz",
            "full_name": "Жаңа Студент",
            "password": "secure-pass-123",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "new@demo.kz"
    assert body["role"] == "student"
    assert "password" not in res.text

    # Қайталанатын email -> 409
    dup = client.post(
        "/api/auth/register",
        json={
            "email": "new@demo.kz",
            "full_name": "Жаңа Студент",
            "password": "secure-pass-123",
        },
    )
    assert dup.status_code == 409

    # Клиенттен рөл жіберу (mass assignment) -> 422
    mass_assign = client.post(
        "/api/auth/register",
        json={
            "email": "hack@demo.kz",
            "full_name": "Хакер",
            "password": "secure-pass-123",
            "role": "admin",
        },
    )
    assert mass_assign.status_code == 422


def test_auth_config_returns_public_keycloak_settings(client):
    res = client.get("/api/auth/config")
    assert res.status_code == 200
    body = res.json()
    assert set(body.keys()) == {"url", "realm", "clientId"}
    assert body["realm"] == "quizai"
    assert body["clientId"]
    assert "password" not in res.text.lower()
    assert "secret" not in res.text.lower()


def test_internal_url_used_for_jwks_and_external_url_for_issuer(
    monkeypatch,
    make_token,
    public_key,
):
    from types import SimpleNamespace

    import jwt
    import pytest

    from app.core import security
    from app.core.config import Settings

    # 1) KEYCLOAK_INTERNAL_URL бос болса -> сыртқы keycloak_url қолданылады
    local_cfg = Settings(
        _env_file=None,
        KEYCLOAK_ISSUER="http://localhost:8080/auth/realms/quizai",
        KEYCLOAK_INTERNAL_URL=None,
        KEYCLOAK_JWKS_URL=None,
    )
    assert local_cfg.keycloak_url == "http://localhost:8080/auth"
    assert local_cfg.keycloak_internal_url == "http://localhost:8080/auth"
    assert local_cfg.jwks_url == (
        "http://localhost:8080/auth/realms/quizai/protocol/openid-connect/certs"
    )

    # 2) KEYCLOAK_INTERNAL_URL берілсе -> JWKS ішкі адрестен, iss сыртқы адрестен
    compose_cfg = Settings(
        _env_file=None,
        KEYCLOAK_ISSUER="http://localhost:8080/auth/realms/quizai",
        KEYCLOAK_INTERNAL_URL="http://keycloak:8080/auth",
        KEYCLOAK_JWKS_URL=None,
    )
    assert compose_cfg.keycloak_internal_url == "http://keycloak:8080/auth"
    assert compose_cfg.jwks_url == (
        "http://keycloak:8080/auth/realms/quizai/protocol/openid-connect/certs"
    )

    captured_urls: list[str] = []

    class _FakeJWKClient:
        def __init__(self, uri: str, cache_keys: bool = True) -> None:
            captured_urls.append(uri)

        def get_signing_key_from_jwt(self, token: str):
            return SimpleNamespace(key=public_key)

    monkeypatch.setattr(security, "PyJWKClient", _FakeJWKClient)

    verifier = security.KeycloakVerifier(
        jwks_url=compose_cfg.jwks_url,
        issuer=compose_cfg.keycloak_issuer,
        audience=compose_cfg.keycloak_audience,
    )
    assert captured_urls == [
        "http://keycloak:8080/auth/realms/quizai/protocol/openid-connect/certs"
    ]

    # Сыртқы iss бар токен өтеді
    valid_token = make_token(iss="http://localhost:8080/auth/realms/quizai")
    claims = verifier.verify(valid_token)
    assert claims["iss"] == "http://localhost:8080/auth/realms/quizai"

    # Ішкі iss бар токен қабылданбайды
    internal_iss_token = make_token(iss="http://keycloak:8080/auth/realms/quizai")
    with pytest.raises(jwt.InvalidIssuerError):
        verifier.verify(internal_iss_token)
