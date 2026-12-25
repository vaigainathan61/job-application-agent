from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    mistral_api_key: str = ""
    ai_provider: str = "mistral"
    mistral_model: str = "mistral-small-latest"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"
    frontend_url: str = "http://localhost:5173"
    upload_dir: str = "uploads"
    tailored_resumes_dir: str = "generated_resumes"
    cover_letters_dir: str = "generated_cover_letters"
    artifacts_dir: str = "automation_artifacts"
    automation_headless: bool = True
    scheduler_enabled: bool = True
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_refresh_token: str = ""
    gmail_sender: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
