from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/company_management"

    jwt_secret: str
    jwt_refresh_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""

    frontend_url: str = "http://localhost:3000"
    environment: str = "development"

    # IANA timezone used to evaluate business-hours rules (e.g. the "late" check-in
    # cutoff). Timestamps are still stored in UTC — this only affects local-time comparisons.
    business_timezone: str = "Asia/Karachi"

    # Domain used to auto-generate a new employee's login email from their name.
    company_email_domain: str = "imta.dev"

    # When true, signed-in users can do nothing: every API route except login/logout/me and
    # the public website is refused. The frontend shows only the warning screen.
    portal_locked: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
