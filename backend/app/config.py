"""Application configuration settings."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "revenue_intelligence.db"


class Settings(BaseSettings):
    app_env: str = "development"
    database_path: str = str(DEFAULT_DB_PATH)
    dataset_seed: int = 202604
    auto_seed_on_startup: bool = True
    live_llm_enabled: bool = False
    port: int = 8000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def sqlite_url(self) -> str:
        db_file = Path(self.database_path)
        if not db_file.is_absolute():
            db_file = (BACKEND_DIR / db_file).resolve()
        db_file.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_file.as_posix()}"


settings = Settings()
