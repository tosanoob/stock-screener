from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env từ thư mục gốc project (backend/) bất kể chạy từ đâu
_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ── Database ────────────────────────────────────────────────────
    postgres_user: str = "stockuser"
    postgres_password: str = "stockpass"
    postgres_db: str = "stockdb"
    postgres_host: str = "localhost"
    postgres_port: int = 5300

    # Có thể override toàn bộ URL trực tiếp qua .env (DATABASE_URL / DATABASE_URL_SYNC)
    database_url: str = ""
    database_url_sync: str = ""

    def model_post_init(self, __context: object) -> None:
        """Tự build DATABASE_URL từ các phần nếu không được override."""
        base = (
            f"{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
        if not self.database_url:
            object.__setattr__(self, "database_url", f"postgresql+asyncpg://{base}")
        if not self.database_url_sync:
            object.__setattr__(self, "database_url_sync", f"postgresql+psycopg2://{base}")

    # ── Redis / Celery ──────────────────────────────────────────────
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_url: str = ""
    celery_broker_url: str = ""
    celery_result_backend: str = ""

    def __init__(self, **data):  # type: ignore[override]
        super().__init__(**data)
        # Build Redis URLs nếu không được override
        base_redis = f"redis://{self.redis_host}:{self.redis_port}"
        if not self.redis_url:
            object.__setattr__(self, "redis_url", f"{base_redis}/0")
        if not self.celery_broker_url:
            object.__setattr__(self, "celery_broker_url", f"{base_redis}/0")
        if not self.celery_result_backend:
            object.__setattr__(self, "celery_result_backend", f"{base_redis}/1")

    # ── App ─────────────────────────────────────────────────────────
    secret_key: str = "change-me-in-production"
    debug: bool = False

    # ── vnstock ────────────────────────────────────────────────────
    vnstock_source: str = "TCBS"  # TCBS | SSI | VCI


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Singleton tiện dùng
settings = get_settings()
