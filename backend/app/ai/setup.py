"""Chooses the adapters. To change the vector database, change it here."""

from app.ai.adapters.chroma_store import chroma_at, temporary_chroma
from app.ai.adapters.model_client import connect
from app.ai.evals.judge import Judge
from app.ai.rag.embedding.index import PolicyIndex
from app.settings import Settings, split_model


def make_policy_index(settings: Settings) -> PolicyIndex:
    return PolicyIndex(connect(settings, settings.embedding_model), chroma_at(settings.chroma_url))


def make_temporary_policy_index(settings: Settings) -> PolicyIndex:
    """The same model, with an empty store that nothing else uses."""
    return PolicyIndex(connect(settings, settings.embedding_model), temporary_chroma())


def make_judge(settings: Settings) -> Judge:
    provider, _ = split_model(settings.judge_model)
    if not settings.key_of(provider):
        raise SystemExit(f"{provider.upper()}_API_KEY is empty in .env, but JUDGE_MODEL needs it")
    return Judge(connect(settings, settings.judge_model, timeout=60))  # Nobody is waiting
