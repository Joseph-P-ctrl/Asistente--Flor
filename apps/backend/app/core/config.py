from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_VOSK_MODEL_PATH = str(BACKEND_ROOT / "models" / "vosk-model-small-es-0.42")


class Settings(BaseSettings):
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    database_url: str = "sqlite:///./flor_de_maria.db"
    jwt_secret: str = "replace-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    allowed_origins: str = "*"
    ollama_base_url: str = "http://localhost:11434"
    openai_api_key: str = ""
    voice_auto_listen: bool = True
    voice_sample_rate: int = 16000
    vosk_model_path: str = DEFAULT_VOSK_MODEL_PATH

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)


settings = Settings()
