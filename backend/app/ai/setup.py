"""Chooses the adapters. To change the vector database, change it here."""

from app.ai.adapters.chroma_store import chroma_at
from app.ai.adapters.model_client import connect
from app.ai.rag.embedding.index import PolicyIndex
from app.settings import Settings


def make_policy_index(settings: Settings) -> PolicyIndex:
    return PolicyIndex(connect(settings, settings.embedding_model), chroma_at(settings.chroma_url))
