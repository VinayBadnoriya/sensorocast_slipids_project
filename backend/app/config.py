"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    LLM_API_KEY: str = Field(..., description="Gemini API key")
    LLM_MODEL: str = Field(default="gemini-1.5-flash", description="Gemini model name")
    VECTOR_DB_PATH: str = Field(default="./vector_db", description="ChromaDB persistence path")
    FRONTEND_URL: str = Field(default="http://localhost:5173", description="Frontend URL for CORS")
    PORT: int = Field(default=8000, description="Backend port")
    DEBUG: bool = Field(default=True, description="Debug mode")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @field_validator("VECTOR_DB_PATH")
    @classmethod
    def validate_vector_path(cls, v: str) -> str:
        """Ensure vector DB path is a valid path."""
        return str(Path(v).resolve())


_settings = None


def get_settings() -> Settings:
    """Get singleton settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


settings = get_settings()