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
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
        load_settings(env_file=None)

    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    settings = load_settings(env_file=None)
    assert settings.embedding_model == "gemini:gemini-embedding-001"
    assert "gemini-secret" not in repr(settings)


@pytest.mark.parametrize("model", ["", "text-embedding-3-small", "nobody:model", "openai:"])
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
