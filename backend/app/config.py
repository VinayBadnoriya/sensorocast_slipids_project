"""Application configuration loaded from environment variables."""

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    LLM_API_KEY: str = Field(..., description="Primary Gemini API key")
    LLM_API_KEY_2: str = Field(default="", description="Secondary Gemini API key (fallback for rate limits)")
    LLM_API_KEY_3: str = Field(default="", description="Tertiary Gemini API key (fallback for rate limits)")
    LLM_MODEL: str = Field(default="gemini-3.5-flash-lite", description="Gemini model name")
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

    @property
    def api_keys(self) -> list[str]:
        """Return ordered list of non-empty API keys for rotation."""
        keys = [self.LLM_API_KEY]
        if self.LLM_API_KEY_2:
            keys.append(self.LLM_API_KEY_2)
        if self.LLM_API_KEY_3:
            keys.append(self.LLM_API_KEY_3)
        return keys


_settings = None


def get_settings() -> Settings:
    """Get singleton settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


settings = get_settings()