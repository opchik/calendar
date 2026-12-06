from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parents[2] if len(PACKAGE_DIR.parents) > 2 else PACKAGE_DIR


def _split_csv(value: str | list[str] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    """Configuration shared by the API and worker services.

    Every value can be supplied through environment variables. A ``.env`` file in
    the repository root (or the current directory) is used for local development.
    """

    model_config = SettingsConfigDict(
        env_file=(Path(".env"), REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["dev", "prod"] = "dev"
    app_name: str = "Планы"

    database_url: str = "postgresql+asyncpg://calendar:calendar@localhost:5432/calendar"
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_recycle: int = 1800

    bot_token: str = ""
    bot_mode: Literal["polling", "webhook"] = "polling"
    bot_username: str | None = None
    app_short_name: str | None = None
    public_url: str = "http://localhost:8080"
    webhook_secret: str = ""

    keycloak_enabled: bool = False
    keycloak_issuer: str = ""
    keycloak_client_id: str = ""
    keycloak_client_secret: str = ""
    keycloak_scopes: str = "openid profile email"
    keycloak_redirect_uri: str = ""
    keycloak_authorization_endpoint: str | None = None
    keycloak_token_endpoint: str | None = None
    keycloak_jwks_uri: str | None = None

    dev_bypass_auth: bool = False
    session_ttl_sec: int = 30 * 24 * 60 * 60
    init_data_max_age_sec: int = 24 * 60 * 60
    reminder_interval_sec: int = 60

    host: str = "0.0.0.0"
    port: int = 8000
    worker_port: int = 8081

    upload_dir: Path = REPO_ROOT / "data" / "uploads"
    max_cover_mb: int = 5

    # Baseline abuse protection. Implemented in the service itself so it works
    # even when the app is exposed without an extra reverse proxy.
    rate_limit_enabled: bool = True
    rate_limit_rpm: int = 180
    rate_limit_auth_rpm: int = 12
    rate_limit_write_rpm: int = 90
    max_request_mb: int = 12
    csrf_protection: bool = True
    allowed_origins: str = ""
    trust_proxy: bool = False

    @field_validator("public_url", "keycloak_issuer")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @property
    def upload_dir_path(self) -> Path:
        return self.upload_dir.resolve()

    @property
    def max_cover_bytes(self) -> int:
        return self.max_cover_mb * 1024 * 1024

    @property
    def max_request_bytes(self) -> int:
        return self.max_request_mb * 1024 * 1024

    @property
    def is_dev_mode(self) -> bool:
        """Local auth bypass, never active for an HTTPS public URL."""
        return self.dev_bypass_auth and not self.public_url.startswith("https://")

    @property
    def effective_webhook_secret(self) -> str:
        if self.webhook_secret:
            return self.webhook_secret
        if self.bot_token:
            return hashlib.sha256(self.bot_token.encode()).hexdigest()[:32]
        return "dev-webhook-secret"

    @property
    def app_url(self) -> str:
        return self.public_url or f"http://localhost:{self.port}"

    @property
    def keycloak_enabled_effective(self) -> bool:
        return bool(
            self.keycloak_enabled and self.keycloak_issuer and self.keycloak_client_id
        )

    @property
    def keycloak_redirect(self) -> str:
        return (
            self.keycloak_redirect_uri
            or f"{self.app_url}/api/v1/auth/keycloak/callback"
        )

    @property
    def secure_cookies(self) -> bool:
        return self.public_url.startswith("https://")

    @property
    def allowed_origins_list(self) -> list[str]:
        origins = {self.app_url}
        if self.public_url:
            origins.add(self.public_url)
        origins.update(_split_csv(self.allowed_origins))
        return sorted(origins)

    def share_url(self, event_id: str) -> str:
        if self.bot_username and self.app_short_name:
            return (
                f"https://t.me/{self.bot_username}/{self.app_short_name}"
                f"?startapp=event_{event_id}"
            )
        return f"{self.app_url}?startapp=event_{event_id}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
