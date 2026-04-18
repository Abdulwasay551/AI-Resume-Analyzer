from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./resume_analyzer.db"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:1b"
    upload_dir: str = "static/uploads"
    max_upload_size: int = 10485760  # 10MB
    session_expiry_days: int = 7
    
    class Config:
        env_file = ".env"


@lru_cache()
def get_settings():
    return Settings()
