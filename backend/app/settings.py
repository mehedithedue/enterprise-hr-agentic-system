from pathlib import Path
from typing import Any, NamedTuple, Self

from pydantic import (
    Field,
    SecretStr,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND.parent / ".env"

LOCAL = "local"  # Runs on this computer, so it needs no key
LOCAL_EMBEDDING = f"{LOCAL}:all-MiniLM-L6-v2"


class Provider(NamedTuple):
    """A company that runs models and accepts the same requests as OpenAI."""

    address: str
    language_model: str
    embedding_model: str = LOCAL_EMBEDDING  # For companies without one


# AI_PROVIDER in .env chooses one of these. To add one, add it here and its key to Settings.
PROVIDERS = {
    "gemini": Provider(
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "gemini:gemini-3.8-flash",
        "gemini:gemini-embedding-001",
    ),
    "groq": Provider("https://api.groq.com/openai/v1", "groq:openai/gpt-oss-120b"),
    "openai": Provider(
        "https://api.openai.com/v1", "openai:gpt-5.5", "openai:text-embedding-3-small"
    ),
    "xai": Provider("https://api.x.ai/v1", "xai:grok-4.7"),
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
    # The one line to change when a provider stops or runs out of credit.
    ai_provider: str = "openai"
    # These follow ai_provider, unless they are set too.
    embedding_model: str = ""
    chat_model: str = ""  # Writes the assistant's answers
    judge_model: str = ""  # Only `make eval` uses it
    # Takes over search by meaning when embedding_model is down. Empty means no backup.
    embedding_backup: str = ""
    # Answers when chat_model is down or out of credit. Best from another provider.
    chat_backup: str = ""

    # Only the key of a provider that is used must be filled in.
    gemini_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    openai_api_key: SecretStr = SecretStr("")
    xai_api_key: SecretStr = SecretStr("")

    def keys_of(self, provider: str) -> list[str]:
        """One key, or several with commas between them."""
        keys: SecretStr = getattr(self, f"{provider}_api_key")
        return [key.strip() for key in keys.get_secret_value().split(",") if key.strip()]

    @model_validator(mode="before")
    @classmethod
    def models_follow_the_provider(cls, given: dict[str, Any]) -> dict[str, Any]:
        # An empty line in .env counts as not set.
        choices = {
            "ai_provider",
            "embedding_model",
            "embedding_backup",
            "chat_model",
            "chat_backup",
            "judge_model",
        }
        given = {name: v for name, v in given.items() if v != "" or name not in choices}
        provider = PROVIDERS.get(given.get("ai_provider", "openai"))
        if provider is None:
            return given  # The check below names the mistake
        follow = {
            "embedding_model": provider.embedding_model,
            "chat_model": provider.language_model,
            "judge_model": provider.language_model,
        }
        return follow | given

    @field_validator("ai_provider")
    @classmethod
    def is_known(cls, provider: str) -> str:
        if provider not in PROVIDERS:
            raise ValueError(f"choose one of {', '.join(PROVIDERS)}")
        return provider

    @field_validator(
        "embedding_model", "embedding_backup", "chat_model", "chat_backup", "judge_model"
    )
    @classmethod
    def has_known_provider(cls, model: str, info: ValidationInfo) -> str:
        provider, name = split_model(model)
        if model == "":  # Not set
            return model
        # The model on this computer only embeds. It can't write.
        if model == LOCAL_EMBEDDING and str(info.field_name).startswith("embedding"):
            return model
        if provider not in PROVIDERS or not name:
            raise ValueError(f"write it as provider:model, with one of {', '.join(PROVIDERS)}")
        return model

    @model_validator(mode="after")
    def has_the_key_it_needs(self) -> Self:
        if self.embedding_backup == self.embedding_model:
            self.embedding_backup = ""  # Happens when AI_PROVIDER changes to one that uses it
        if self.chat_backup == self.chat_model:
            self.chat_backup = ""
        needed = {"AI_PROVIDER": self.ai_provider} if "ai_provider" in self.model_fields_set else {}
        for setting in ("embedding_model", "embedding_backup", "chat_model", "chat_backup"):
            if model := getattr(self, setting):
                needed[setting.upper()] = split_model(model)[0]
        for setting, provider in needed.items():
            if provider != LOCAL and not self.keys_of(provider):
                raise ValueError(f"{provider.upper()}_API_KEY is empty, but {setting} needs it")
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
