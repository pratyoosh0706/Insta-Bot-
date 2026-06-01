from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    groq_api_key: str = ""

    meta_page_access_token: str = ""
    meta_verify_token: str = ""
    app_url: str = "http://localhost:8000"

    database_url: str = "sqlite+aiosqlite:///./instagram_bot.db"

    admin_api_key: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
