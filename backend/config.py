"""Application configuration."""

from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    google_api_key: str = ""
    github_token: str = ""

    database_url: str = f"sqlite:///{PROJECT_ROOT / 'database' / 'company_brain.db'}"
    qdrant_path: str = str(PROJECT_ROOT / "database" / "qdrant_data")
    upload_dir: str = str(PROJECT_ROOT / "data" / "documents")
    meetings_dir: str = str(PROJECT_ROOT / "data" / "meetings")
    repos_dir: str = str(PROJECT_ROOT / "data" / "repos")

    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "models/gemini-embedding-001"
    embedding_dimension: int = 3072

    api_host: str = "127.0.0.1"
    api_port: int = 8000

    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()


def ensure_directories() -> None:
    settings = get_settings()
    for path in [
        settings.upload_dir,
        settings.meetings_dir,
        settings.repos_dir,
        PROJECT_ROOT / "database",
    ]:
        Path(path).mkdir(parents=True, exist_ok=True)
