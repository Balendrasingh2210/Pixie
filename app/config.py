"""Application settings, loaded from environment / .env via pydantic-settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Resend
    resend_api_key: str = ""
    # The address the agent sends replies from. MUST be a verified Resend sender
    # domain, e.g. "Agent <agent@yourdomain.com>".
    agent_from_address: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
