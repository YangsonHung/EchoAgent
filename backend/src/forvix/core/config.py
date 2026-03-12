from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseModel):
    name: str = "Forvix"
    env: Literal["local", "test", "staging", "production"] = "local"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000


class DatabaseSettings(BaseModel):
    url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/forvix"


class RedisSettingsModel(BaseModel):
    url: str = "redis://localhost:6379/0"


class AuthSettings(BaseModel):
    secret: SecretStr = Field(default=SecretStr("change-me-in-production-32-chars"))
    token_lifetime_seconds: int = 3600


class TaskSettings(BaseModel):
    queue_name: str = "forvix:queue"
    eager: bool = False
    heartbeat_minute: str = "*/5"
    sync_interval_seconds: float = 0


class LLMSettings(BaseModel):
    default_model_key: str = "reply-primary"
    default_provider: str = "deepseek"
    default_model_name: str = "deepseek-reasoner"
    default_api_key_ref: str = "DEEPSEEK_API_KEY"
    default_api_base: str | None = "https://api.deepseek.com"
    request_timeout_seconds: int = 60


class RPCSettings(BaseModel):
    sync_interval_seconds: int = 30
    request_timeout_seconds: int = 15


class StreamSettings(BaseModel):
    redis_channel_prefix: str = "conversation"


class LoggingSettings(BaseModel):
    level: str = "INFO"
    json_logs: bool = False


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore",
    )

    app: AppSettings = AppSettings()
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettingsModel = RedisSettingsModel()
    auth: AuthSettings = AuthSettings()
    task: TaskSettings = TaskSettings()
    llm: LLMSettings = LLMSettings()
    rpc: RPCSettings = RPCSettings()
    stream: StreamSettings = StreamSettings()
    logging: LoggingSettings = LoggingSettings()


@lru_cache
def get_settings() -> Settings:
    return Settings()
