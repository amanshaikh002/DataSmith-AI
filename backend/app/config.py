from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    groq_api_key: str
    cors_origins: str = "http://localhost:5173,http://localhost:8000"
    max_file_size_mb: int = 50
    session_ttl_seconds: int = 3600
    whisper_model: str = "base"  # tiny/base/small/medium — balance speed vs accuracy
    groq_model: str = "llama-3.3-70b-versatile"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


settings = Settings()
