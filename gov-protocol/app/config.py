from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./govprotocol.db"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "dev_secret_key_change_in_production_please"
    audio_dir: str = "./audio_data"
    chroma_dir: str = "./chroma_data"
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    test_mode: bool = True
    access_token_expire_hours: int = 8

    class Config:
        env_file = ".env"


settings = Settings()
