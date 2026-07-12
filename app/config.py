from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://akwaba:akwaba@localhost:5432/akwaba"
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str = ""
    meta_app_id: str = ""
    meta_app_secret: str = ""
    collect_interval_minutes: int = 15

    class Config:
        env_file = ".env"


settings = Settings()
