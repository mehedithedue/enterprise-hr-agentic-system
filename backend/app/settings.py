from pathlib import Path

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND.parent / ".env"


class Settings(BaseSettings):
    # .env also holds settings for later steps, so unknown names are ignored.
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = Field(default=f"sqlite:///{BACKEND / 'hr.db'}", min_length=1)
    database_busy_timeout_ms: int = Field(default=5000, ge=0)


def load_settings(env_file: Path | None = ENV_FILE) -> Settings:
    try:
        return Settings(_env_file=env_file)
    except ValidationError as error:
        # Pydantic's own message includes the value, which could be a secret.
        problems = [f"  {str(e['loc'][0]).upper()}: {e['msg']}" for e in error.errors()]
        raise SystemExit("\n".join(["Fix these settings in .env:", *problems])) from None
