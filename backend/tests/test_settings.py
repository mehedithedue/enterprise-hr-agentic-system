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
