from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All settings come from environment variables (or a local .env file)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Where PocketBase is reachable from the API server.
    pocketbase_url: str = "http://127.0.0.1:8090"
    # Superuser used by the API for trusted writes (wallet, subscriptions, codes).
    pocketbase_admin_email: str = ""
    pocketbase_admin_password: str = ""
    # Origins allowed to call the API from a browser (JSON list in the environment).
    cors_origins: list[str] = ["http://localhost:5173"]
    # Text to speech. Leave the model dir empty to turn speech off (the API answers 503).
    tts_model_dir: str = ""
    tts_cache_dir: str = "/tmp/zabanto-tts"


@lru_cache
def get_settings() -> Settings:
    return Settings()
