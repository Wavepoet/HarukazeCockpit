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
    VERSION: str = "0.1.0"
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


settings = Settings()
