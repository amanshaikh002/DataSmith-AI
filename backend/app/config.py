from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # LLM priority: Gemini (if key set) → Groq fallback

    # Option 1: Google Gemini — 1M free tokens/day
    # Get key at https://aistudio.google.com/app/apikey (key starts with AIzaSy...)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # Option 2: Groq — 200K free tokens/day with llama-3.1-8b-instant
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"

    cors_origins: str = "http://localhost:5173,http://localhost:8000"
    max_file_size_mb: int = 50
    session_ttl_seconds: int = 3600
    whisper_model: str = "base"

    @property
    def use_gemini(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def active_provider(self) -> str:
        return "gemini" if self.use_gemini else "groq"

    @property
    def active_model(self) -> str:
        return self.gemini_model if self.use_gemini else self.groq_model

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


settings = Settings()
