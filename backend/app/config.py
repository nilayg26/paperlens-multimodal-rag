"""
Application configuration.
Loads environment variables from `.env` and defines local storage paths
for uploaded PDFs, extracted figure images, and the ChromaDB vector store.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base directory of the `backend/` folder
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed application settings loaded from `.env`."""

    # Required secrets & database connection
    gemini_api_key: str = ""
    mysql_url: str = "mysql+pymysql://root@localhost:3306/research_rag"

    # Gemini models used across ingestion and Q&A
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "models/gemini-embedding-001"

    # CORS origin for the Next.js frontend
    frontend_url: str = "http://localhost:3000"

    # Local storage directories (created automatically on startup)
    storage_dir: Path = BASE_DIR / "storage"
    pdf_dir: Path = BASE_DIR / "storage" / "pdfs"
    assets_dir: Path = BASE_DIR / "storage" / "assets"
    chroma_dir: Path = BASE_DIR / "storage" / "chroma"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def ensure_directories(self) -> None:
        """Create local storage folders if they do not exist yet."""
        for folder in (self.storage_dir, self.pdf_dir, self.assets_dir, self.chroma_dir):
            folder.mkdir(parents=True, exist_ok=True)


# Single shared settings instance imported across the app
settings = Settings()
