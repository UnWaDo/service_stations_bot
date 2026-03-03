import tomllib

import pydantic


class Bot(pydantic.BaseModel):
    token: str
    general_log_chat_id: int
    admin_ids: list[int]


class Database(pydantic.BaseModel):
    host: str
    port: int
    user: str
    password: str

    @property
    def url(self) -> str: ...


class PostgresDatabase(Database):
    host: str = "localhost"
    port: int = 5432
    user: str = "postgres"
    password: str = "postgres"
    name: str = "database"

    @property
    def url(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"


class RedisDatabase(Database):
    host: str = "localhost"
    port: int = 6379
    password: str = ""
    db: int = 0

    @property
    def url(self) -> str:
        if self.user:
            return (
                f"redis://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"
            )
        return f"redis://{self.host}:{self.port}/{self.db}"


class Application(pydantic.BaseModel):
    log_level: str = "INFO"
    phone_validation_regex: str = "^\\+7\\d{10}$"
    max_stations_per_page: int = 8
    reminder_period_minutes: int = 10


class Settings(pydantic.BaseModel):
    bot: Bot

    database: PostgresDatabase
    redis: RedisDatabase

    application: Application

    @property
    def database_url(self) -> str:
        return self.database.url

    @property
    def redis_url(self) -> str:
        return self.redis.url


with open("config.toml", "rb") as f:
    settings = Settings(**tomllib.load(f))
