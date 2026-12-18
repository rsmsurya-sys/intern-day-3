"""
Application configuration loaded from environment variables (.env).
Uses python-dotenv so beginners can easily manage settings in a .env file.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project (bloghub/)
BASE_DIR = Path(__file__).resolve().parent

# Load variables from .env file if it exists
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Central place for application settings."""

    APP_NAME: str = os.getenv("APP_NAME", "BlogHub")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

    # JWT Settings
    SECRET_KEY: str = os.getenv("SECRET_KEY", "unsafe-default-key-change-in-env")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )

    # Database URL (defaults to local SQLite file)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./bloghub.db")

    # Comma-separated list of allowed CORS origins
    CORS_ORIGINS_RAW: str = os.getenv("CORS_ORIGINS", "*")

    # Upload directory path
    UPLOAD_DIR: Path = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS_ORIGINS into a list of strings."""
        if self.CORS_ORIGINS_RAW.strip() == "*":
            return ["*"]
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS_RAW.split(",")
            if origin.strip()
        ]


# Create a single settings instance to import across the app
settings = Settings()

# Ensure the uploads folder always exists on startup
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
