from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mysql_database: str = "email_intelligence"
    mysql_user: str = "email_app"
    mysql_password: SecretStr = SecretStr("")
    database_host: str = "database"
    database_port: int = 3306
    redis_url: str = "redis://redis:6379/0"
    ollama_url: str = "http://ollama:11434"
    ollama_model: str = "qwen2.5-coder:3b"
    email_analysis_auto_enqueue: bool = True
    app_language: str = "pt-BR"
    scheduler_heartbeat_seconds: int = 60

    @property
    def database_url(self) -> str:
        return URL.create(
            drivername="mysql+pymysql",
            username=self.mysql_user,
            password=self.mysql_password.get_secret_value(),
            host=self.database_host,
            port=self.database_port,
            database=self.mysql_database,
        ).render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
