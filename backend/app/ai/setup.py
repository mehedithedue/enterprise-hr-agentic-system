"""Chooses the adapters and the engine. To change the vector database, change it here."""

from collections.abc import Callable

from sqlalchemy.orm import Session

from app.ai.adapters.chroma_store import chroma_at, temporary_chroma
from app.ai.adapters.local_embedder import local_embedder
from app.ai.adapters.model_client import connect
from app.ai.agent.answering import AnsweringModel
from app.ai.agent.engine import AssistantEngine
from app.ai.agent.python_engine import PythonEngine
from app.ai.evals.judge import Judge
from app.ai.ports import Embedder
from app.ai.rag.embedding.index import PolicyIndex
from app.services.permissions import Actor
from app.services.policies import PolicyService
from app.settings import LOCAL, Settings, split_model

# An engine works for one signed-in person, so each request makes its own.
NewEngine = Callable[[Session, Actor], AssistantEngine]


def make_embedder(settings: Settings, name: str) -> Embedder:
    return local_embedder(name) if split_model(name)[0] == LOCAL else connect(settings, name)


def make_policy_index(settings: Settings) -> PolicyIndex:
    backup = settings.embedding_backup
    return PolicyIndex(
        make_embedder(settings, settings.embedding_model),
        chroma_at(settings.chroma_url),
        backup=make_embedder(settings, backup) if backup else None,
    )


def make_temporary_policy_index(settings: Settings) -> PolicyIndex:
    """The same model, with an empty store that nothing else uses.

    Without the backup, so the scores are always about one model.
    """
    return PolicyIndex(make_embedder(settings, settings.embedding_model), temporary_chroma())


def make_judge(settings: Settings) -> Judge:
    provider, _ = split_model(settings.judge_model)
    if not settings.keys_of(provider):
        raise SystemExit(f"{provider.upper()}_API_KEY is empty in .env, but JUDGE_MODEL needs it")
    return Judge(connect(settings, settings.judge_model, timeout=60))  # Nobody is waiting


def make_answering_model(settings: Settings) -> AnsweringModel:
    """Someone is waiting, so each model gets one retry and not two."""
    backup = settings.chat_backup
    return AnsweringModel(
        connect(settings, settings.chat_model, retries=1),
        backup=connect(settings, backup, retries=1) if backup else None,
    )


def make_engine_factory(settings: Settings, index: PolicyIndex) -> NewEngine:
    model = make_answering_model(settings)
    return lambda session, actor: PythonEngine(model, PolicyService(session, actor, index))
