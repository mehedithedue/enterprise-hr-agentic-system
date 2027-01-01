"""Embedding on this computer, with a made-up model in place of the real one."""

import pytest

from app.ai.adapters.local_embedder import LocalEmbedder
from app.ai.ports import AIError


def test_each_text_gets_plain_numbers_in_order():
    embedder = LocalEmbedder("local:some-model", lambda: lambda texts: [[len(t)] for t in texts])

    vectors = embedder.embed(["a", "bcd"])

    assert vectors == [[1.0], [3.0]]
    assert all(type(value) is float for vector in vectors for value in vector)


def test_the_model_is_loaded_once_and_only_when_needed():
    loaded = []

    def load():
        loaded.append(1)
        return lambda texts: [[1.0] for _ in texts]

    embedder = LocalEmbedder("local:some-model", load)
    assert loaded == []
    embedder.embed(["a"])
    embedder.embed(["b"])

    assert loaded == [1]


def test_a_model_that_can_not_be_downloaded_is_our_own_error():
    def offline():
        raise OSError("private address")

    with pytest.raises(AIError) as failed:
        LocalEmbedder("local:some-model", offline).embed(["a"])

    assert "private address" not in str(failed.value)
