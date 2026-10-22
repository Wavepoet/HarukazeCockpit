"""Application configuration management based on Pydantic Settings."""

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Base Information
    PROJECT_NAME: str = "hzrukaze-cockpit-backend"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False

    # Database Configuration (PostgreSQL with asyncpg)
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "hzrukaze"
    POSTGRES_PASSWORD: str = "hzrukaze_secret_dev"
    POSTGRES_DB: str = "hzrukaze_core"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # Temporal Workflow Engine Configuration
    TEMPORAL_HOST: str = "localhost:7233"
    TEMPORAL_NAMESPACE: str = "default"
    TEMPORAL_TASK_QUEUE: str = "hzrukaze-ops-queue"
    TEMPORAL_MAX_PENDING_APPROVALS: int = 200
    EMBEDDED_WORKER: bool = False

    # OpenBao Credential Vault Configuration
    OPENBAO_URL: str = "http://localhost:8200"
    OPENBAO_TOKEN: str = "root_token_dev"
    OPENBAO_MOUNT_POINT: str = "secret"
    OPENBAO_TIMEOUT: float = 10.0

    # Authentication & Security Configuration
    JWT_SECRET_KEY: str = "hzrukaze_jwt_secret_dev_key_at_least_32_bytes_long"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120  # Default 2 hours, configurable

    # Password complexity rule regex. Default: 6+ chars, upper, lower, digit, special symbol.
    # Set to empty or None to disable password strength/length restrictions.
    PASSWORD_COMPLEXITY_REGEX: str | None = (
        r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]).{6,}$"
    )
    PASSWORD_RULE_DESCRIPTION: str = (
        "密码必须至少包含 6 位字符，并同时包含大写字母、小写字母、数字及特殊符号"
    )

    # Initial admin bootstrap on empty database
    INITIAL_ADMIN_USERNAME: str = "admin"
    INITIAL_ADMIN_PASSWORD: str = "Admin@Hzrukaze2026!"


settings = Settings()
