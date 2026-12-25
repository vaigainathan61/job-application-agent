from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    mistral_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    frontend_url: str = "http://localhost:5173"
    upload_dir: str = "uploads"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
