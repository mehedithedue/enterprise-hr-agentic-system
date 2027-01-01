from pathlib import Path
from typing import Self

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND.parent / ".env"

# Companies that run models and accept the same requests as OpenAI. To add one, add its address
# here and its key to Settings.
PROVIDERS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "groq": "https://api.groq.com/openai/v1",
    "openai": "https://api.openai.com/v1",
    "xai": "https://api.x.ai/v1",
}


def split_model(model: str) -> tuple[str, str]:
    """ "openai:text-embedding-3-small" -> the provider and its own name for the model."""
    provider, _, name = model.partition(":")
    return provider, name


class Settings(BaseSettings):
    # .env also holds settings for later steps, so unknown names are ignored.
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = Field(default=f"sqlite:///{BACKEND / 'hr.db'}", min_length=1)
    database_busy_timeout_ms: int = Field(default=5000, ge=0)

    chroma_url: str = Field(default="http://localhost:8001", pattern=r"^https?://[^/]+$")
    embedding_model: str = "openai:text-embedding-3-small"
    judge_model: str = "openai:gpt-5.5"  # Only `make eval` uses it

    # Only the key of a provider that is used must be filled in.
    gemini_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    openai_api_key: SecretStr = SecretStr("")
    xai_api_key: SecretStr = SecretStr("")

    def key_of(self, provider: str) -> str:
        key: SecretStr = getattr(self, f"{provider}_api_key")
        return key.get_secret_value()

    @field_validator("embedding_model", "judge_model")
    @classmethod
    def has_known_provider(cls, model: str) -> str:
        provider, name = split_model(model)
        if provider not in PROVIDERS or not name:
            raise ValueError(f"write it as provider:model, with one of {', '.join(PROVIDERS)}")
        return model

    @model_validator(mode="after")
    def has_the_key_it_needs(self) -> Self:
        provider, _ = split_model(self.embedding_model)
        if not self.key_of(provider):
            raise ValueError(f"{provider.upper()}_API_KEY is empty, but EMBEDDING_MODEL needs it")
        return self


def load_settings(env_file: Path | None = ENV_FILE) -> Settings:
    try:
        return Settings(_env_file=env_file)
    except ValidationError as error:
        # Pydantic's own message includes the value, which could be a secret.
        problems = [
            "  " + ": ".join([*(str(name).upper() for name in e["loc"][:1]), e["msg"]])
            for e in error.errors()
        ]
        raise SystemExit("\n".join(["Fix these settings in .env:", *problems])) from None
