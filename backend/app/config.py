from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All settings come from environment variables (or a local .env file)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Where PocketBase is reachable from the API server.
    pocketbase_url: str = "http://127.0.0.1:8090"
    # Admin account used by the API for trusted writes (wallet, progress rewrites).
    pocketbase_admin_email: str = ""
    pocketbase_admin_password: str = ""
    # Origins allowed to call the API from a browser.
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
