from typing import Any, Literal, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    PROJECT_NAME: str = "QuizAI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Database (PostgreSQL)
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "quizai"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "quizai"
    DATABASE_URL: Optional[str] = None
    database_url: str = ""

    # Keycloak
    KEYCLOAK_ISSUER: str = "http://localhost:8080/realms/quizai"
    KEYCLOAK_INTERNAL_URL: Optional[str] = None
    KEYCLOAK_JWKS_URL: Optional[str] = None
    KEYCLOAK_AUDIENCE: str = "quizai-api"
    KEYCLOAK_CLIENT_ID: str = "quizai-web"
    KC_BOOTSTRAP_ADMIN_USERNAME: str = "admin"
    KC_BOOTSTRAP_ADMIN_PASSWORD: str = ""

    # LLM (Ollama / Fake)
    LLM_PROVIDER: Literal["ollama", "fake"] = "ollama"
    LLM_BASE_URL: str = "http://127.0.0.1:11434"
    LLM_MODEL: str = "qwen2.5:3b"
    LLM_TIMEOUT_SECONDS: float = 60.0

    def model_post_init(self, __context: Any) -> None:
        if not self.database_url:
            if self.DATABASE_URL:
                self.database_url = self.DATABASE_URL
            else:
                self.database_url = (
                    f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                    f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
                )
        # Docker (127.0.0.1:5432) кезінде localhost IPv6-ға тірелмеуі үшін
        if "@localhost:" in self.database_url:
            self.database_url = self.database_url.replace(
                "@localhost:", "@127.0.0.1:", 1
            )

    @property
    def environment(self) -> str:
        return self.ENVIRONMENT

    @property
    def keycloak_issuer(self) -> str:
        return self.KEYCLOAK_ISSUER

    @property
    def keycloak_audience(self) -> str:
        return self.KEYCLOAK_AUDIENCE

    @property
    def keycloak_client_id(self) -> str:
        return self.KEYCLOAK_CLIENT_ID

    @property
    def keycloak_base_url(self) -> str:
        return self.KEYCLOAK_ISSUER.split("/realms/", 1)[0].rstrip("/")

    @property
    def keycloak_url(self) -> str:
        return self.keycloak_base_url

    @property
    def keycloak_internal_url(self) -> str:
        raw = (self.KEYCLOAK_INTERNAL_URL or "").strip()
        return (raw or self.keycloak_url).rstrip("/")

    @property
    def keycloak_realm(self) -> str:
        parts = self.KEYCLOAK_ISSUER.split("/realms/", 1)
        return parts[1].strip("/") if len(parts) == 2 else "quizai"

    @property
    def jwks_url(self) -> str:
        if self.KEYCLOAK_JWKS_URL:
            return self.KEYCLOAK_JWKS_URL
        return (
            f"{self.keycloak_internal_url}"
            f"/realms/{self.keycloak_realm}/protocol/openid-connect/certs"
        )

    @property
    def llm_provider(self) -> Literal["ollama", "fake"]:
        return self.LLM_PROVIDER

    @property
    def llm_base_url(self) -> str:
        return self.LLM_BASE_URL

    @property
    def llm_model(self) -> str:
        return self.LLM_MODEL

    @property
    def llm_timeout_seconds(self) -> float:
        return self.LLM_TIMEOUT_SECONDS


settings = Settings()
