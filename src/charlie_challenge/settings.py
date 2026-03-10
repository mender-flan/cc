from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Central configuration for the Agent Orchestrator.
    Keys are loaded from the environment or a local `.env` file.
    """

    # OpenAI config. Allows either OPENAI_API_KEY or OPEN_AI_API_KEY
    openai_api_key: str = Field(validation_alias="open_ai_api_key")
    openai_model: str = "gpt-4o"

    # Triage limits
    bot_name: str = "charlie"
    authorized_users: list[str] = []

    model_config = SettingsConfigDict(  # pyright: ignore[reportUnannotatedClassAttribute]
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # In case the user puts other things in .env we don't care about
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
