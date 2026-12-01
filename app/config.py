import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, Dict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="allow")

    APP_NAME: str = "DevUpdate AI – Developer Release Digest"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() in ("true", "1", "yes")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/devupdate_ai.db")

    # Firecrawl Configuration
    FIRECRAWL_API_KEY: Optional[str] = os.getenv("FIRECRAWL_API_KEY", "")
    FIRECRAWL_BASE_URL: str = os.getenv("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev/v1")

    # LLM Configurations
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    DEFAULT_LLM_PROVIDER: str = os.getenv("DEFAULT_LLM_PROVIDER", "gemini")

    # Memento Memory Service
    MEMENTO_API_KEY: Optional[str] = os.getenv("MEMENTO_API_KEY", "")
    MEMENTO_API_URL: str = os.getenv("MEMENTO_API_URL", "https://service.memento-service.org/memento")

    # Monitored Official Software Sources (as defined in Section 4)
    OFFICIAL_SOURCES: Dict[str, str] = {
        "Python": "https://github.com/python/cpython/releases",
        "GitHub": "https://github.com/cli/cli/releases",
        "Docker": "https://github.com/docker/cli/releases",
        "React": "https://github.com/facebook/react/releases",
        "Node.js": "https://github.com/nodejs/node/releases",
        "FastAPI": "https://github.com/tiangolo/fastapi/releases",
        "Visual Studio Code": "https://github.com/microsoft/vscode/releases"
    }

settings = Settings()
