import os
import subprocess
import sys

import pytest

from app.settings import BACKEND, load_settings


def test_numbers_are_converted(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DATABASE_BUSY_TIMEOUT_MS", "250")

    assert load_settings(env_file=None).database_busy_timeout_ms == 250


def test_a_blank_setting_stops_the_app_and_is_named(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DATABASE_URL", "")

    with pytest.raises(SystemExit, match="DATABASE_URL"):
        load_settings(env_file=None)


def test_a_wrong_setting_is_named_without_showing_its_value(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DATABASE_BUSY_TIMEOUT_MS", "secret-typed-in-the-wrong-place")

    with pytest.raises(SystemExit) as stopped:
        load_settings(env_file=None)

    assert "DATABASE_BUSY_TIMEOUT_MS" in str(stopped.value)
    assert "secret-typed" not in str(stopped.value)


def test_the_app_does_not_start_with_a_wrong_setting():
    started = subprocess.run(
        [sys.executable, "-c", "import app.main"],
        cwd=BACKEND,
        env=os.environ | {"DATABASE_URL": ""},
        capture_output=True,
        text=True,
    )

    assert started.returncode == 1
    assert "DATABASE_URL" in started.stderr
    assert "Traceback" not in started.stderr


def test_the_address_of_chroma_must_be_an_address(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CHROMA_URL", "localhost:8001")

    with pytest.raises(SystemExit, match="CHROMA_URL"):
        load_settings(env_file=None)


def test_only_the_key_of_the_chosen_provider_is_needed(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(SystemExit, match="OPENAI_API_KEY"):
        load_settings(env_file=None)

    monkeypatch.setenv("EMBEDDING_MODEL", "gemini:gemini-embedding-001")
    monkeypatch.setenv("CHAT_MODEL", "gemini:some-model")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
        load_settings(env_file=None)

    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    settings = load_settings(env_file=None)
    assert settings.embedding_model == "gemini:gemini-embedding-001"
    assert "gemini-secret" not in repr(settings)


@pytest.mark.parametrize("model", ["text-embedding-3-small", "nobody:model", "openai:"])
def test_a_model_needs_a_known_provider(monkeypatch: pytest.MonkeyPatch, model: str):
    monkeypatch.setenv("EMBEDDING_MODEL", model)

    with pytest.raises(SystemExit, match="EMBEDDING_MODEL: .*gemini, groq, openai, xai"):
        load_settings(env_file=None)


def test_the_app_starts_without_a_key_for_the_judge(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("JUDGE_MODEL", "groq:some-model")

    assert load_settings(env_file=None).judge_model == "groq:some-model"


def test_the_judge_needs_a_known_provider_too(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("JUDGE_MODEL", "nobody:model")

    with pytest.raises(SystemExit, match="JUDGE_MODEL"):
        load_settings(env_file=None)


def test_a_provider_can_have_several_keys(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENAI_API_KEY", "first-secret, second-secret,")

    settings = load_settings(env_file=None)

    assert settings.keys_of("openai") == ["first-secret", "second-secret"]
    assert "secret" not in repr(settings.openai_api_key)


def test_only_commas_is_no_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("OPENAI_API_KEY", " , ")

    with pytest.raises(SystemExit, match="OPENAI_API_KEY"):
        load_settings(env_file=None)


@pytest.mark.parametrize(
    ("provider", "embedding", "judge"),
    [
        ("openai", "openai:", "openai:"),
        ("gemini", "gemini:", "gemini:"),
        ("groq", "local:", "groq:"),  # Groq and xAI have no embedding model
        ("xai", "local:", "xai:"),
    ],
)
def test_one_setting_switches_every_model(
    monkeypatch: pytest.MonkeyPatch, provider: str, embedding: str, judge: str
):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("AI_PROVIDER", provider)
    monkeypatch.setenv(f"{provider.upper()}_API_KEY", "some-key")

    settings = load_settings(env_file=None)

    assert settings.embedding_model.startswith(embedding)
    assert settings.judge_model.startswith(judge)
    assert settings.chat_model == settings.judge_model


def test_one_model_can_still_be_chosen_by_itself(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "some-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "gemini:gemini-embedding-001")
    monkeypatch.setenv("GEMINI_API_KEY", "another-key")

    settings = load_settings(env_file=None)

    assert settings.embedding_model == "gemini:gemini-embedding-001"
    assert settings.judge_model.startswith("groq:")


def test_the_chosen_provider_needs_its_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "")

    with pytest.raises(SystemExit, match="GROQ_API_KEY"):
        load_settings(env_file=None)


def test_an_unknown_provider_is_named(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AI_PROVIDER", "nobody")

    with pytest.raises(SystemExit, match="AI_PROVIDER"):
        load_settings(env_file=None)


def test_an_empty_line_counts_as_not_set(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "some-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "")
    monkeypatch.setenv("JUDGE_MODEL", "")

    settings = load_settings(env_file=None)

    assert settings.embedding_model.startswith("local:")
    assert settings.judge_model.startswith("groq:")


def test_there_is_no_backup_unless_one_is_chosen():
    assert load_settings(env_file=None).embedding_backup == ""


@pytest.mark.parametrize("model", ["all-MiniLM-L6-v2", "nobody:model"])
def test_a_backup_needs_a_known_provider(monkeypatch: pytest.MonkeyPatch, model: str):
    monkeypatch.setenv("EMBEDDING_BACKUP", model)

    with pytest.raises(SystemExit, match="EMBEDDING_BACKUP"):
        load_settings(env_file=None)


def test_a_backup_needs_its_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("EMBEDDING_BACKUP", "gemini:gemini-embedding-001")
    monkeypatch.setenv("GEMINI_API_KEY", "")

    with pytest.raises(SystemExit, match="GEMINI_API_KEY is empty, but EMBEDDING_BACKUP"):
        load_settings(env_file=None)


def test_a_backup_that_is_also_the_main_model_is_left_out(monkeypatch: pytest.MonkeyPatch):
    """So that AI_PROVIDER=groq, which searches with the local model, needs no other change."""
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "some-key")
    monkeypatch.setenv("EMBEDDING_BACKUP", "local:all-MiniLM-L6-v2")

    settings = load_settings(env_file=None)

    assert settings.embedding_model == "local:all-MiniLM-L6-v2"
    assert settings.embedding_backup == ""


@pytest.mark.parametrize("setting", ["CHAT_MODEL", "CHAT_BACKUP"])
@pytest.mark.parametrize("model", ["some-model", "nobody:model", "local:all-MiniLM-L6-v2"])
def test_a_chat_model_needs_a_provider_that_can_chat(
    monkeypatch: pytest.MonkeyPatch, setting: str, model: str
):
    monkeypatch.setenv(setting, model)

    with pytest.raises(SystemExit, match=f"{setting}: .*gemini, groq, openai, xai"):
        load_settings(env_file=None)


@pytest.mark.parametrize("setting", ["CHAT_MODEL", "CHAT_BACKUP"])
def test_a_chat_model_needs_its_key(monkeypatch: pytest.MonkeyPatch, setting: str):
    monkeypatch.setenv(setting, "groq:some-model")
    monkeypatch.setenv("GROQ_API_KEY", "")

    with pytest.raises(SystemExit, match=f"GROQ_API_KEY is empty, but {setting}"):
        load_settings(env_file=None)


def test_a_chat_backup_is_optional_and_never_the_main_model(monkeypatch: pytest.MonkeyPatch):
    assert load_settings(env_file=None).chat_backup == ""

    monkeypatch.setenv("CHAT_MODEL", "openai:some-model")
    monkeypatch.setenv("CHAT_BACKUP", "openai:some-model")
    assert load_settings(env_file=None).chat_backup == ""
