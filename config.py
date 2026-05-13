"""
config.py — Loads all configuration from environment variables.

Pydantic Settings automatically reads from the .env file.
NEVER hardcode secrets — always use environment variables.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "mysql+aiomysql://root:password@localhost:3306/books_api"

    # External API
    OPEN_LIBRARY_BASE_URL: str = "https://openlibrary.org"

    # HTTP client timeout in seconds
    HTTP_TIMEOUT: int = 10

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# Single shared instance — import this everywhere
settings = Settings()
