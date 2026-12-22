"""App settings, read from environment variables (or a .env file in development)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str = "sqlite:///./local.db"
    jwt_secret: str = "dev-only-secret-change-me"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-lite-latest"  # alias Google keeps pointed at the current Flash-Lite model
    gemini_thinking_level: str = ""  # e.g. "low"; empty = model default (fast enough for Flash-Lite)

    access_token_minutes: int = 15
    refresh_token_days: int = 7

    # token bucket: each user can run `rate_capacity` analyses, refilled over `rate_refill_seconds`
    rate_capacity: int = 10
    rate_refill_seconds: int = 3600

    max_upload_bytes: int = 2 * 1024 * 1024  # 2 MB is plenty for a 6-12 month statement
    cors_origins: str = "http://localhost:5173"  # comma separated

    @property
    def sqlalchemy_url(self) -> str:
        # Neon gives "postgresql://..."; SQLAlchemy needs the driver name for psycopg 3.
        url = self.database_url
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url


settings = Settings()
