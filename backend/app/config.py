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

    # Safe output-token budgets & Groq rate-limit settings
    # qwen/qwen3.8-27b enforces 30 RPM, 8,000 TPM, and 1,000 Output TPM (OTPM)
    llm_max_output_tokens: int = 700
    llm_task_max_tokens: int = 350
    groq_rpm_limit: int = 30
    groq_tpm_limit: int = 8000
    groq_otpm_limit: int = 1000
    llm_rate_limit_enabled: bool = True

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
