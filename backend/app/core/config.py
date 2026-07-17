from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MCP Agent Control Plane"
    app_env: str = "development"
    app_operations_mode: Literal["development", "staging", "production"] = "development"
    api_prefix: str = ""
    secret_key: SecretStr = SecretStr("change-me-in-production")
    access_token_expire_minutes: int = 480
    database_url: str = "postgresql+asyncpg://controlplane:controlplane@postgres:5432/controlplane"
    redis_url: str = "redis://redis:6379/0"
    trusted_hosts: list[str] = Field(default_factory=lambda: ["localhost", "127.0.0.1", "backend", "*.local"])
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    request_body_limit_bytes: int = 2_097_152
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    release_gate_enforced: bool = False
    release_gate_paths: list[str] = Field(
        default_factory=lambda: ["/mcp/tool-policies", "/models/policies", "/models/routing-rules"]
    )
    metrics_namespace: str = "mcp_control_plane"
    default_admin_email: str = "admin@example.com"
    default_admin_password: SecretStr = SecretStr("ChangeMe123!")

    @property
    def is_production(self) -> bool:
        return self.app_operations_mode == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()

