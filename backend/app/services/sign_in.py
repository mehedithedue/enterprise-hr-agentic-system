import secrets
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from threading import Lock

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.errors import AppError, invalid
from app.models import Account, AuditResult, SignInSession
from app.services import audit, passwords
from app.services.permissions import Actor

SESSION_LENGTH = timedelta(hours=12)
MAX_ATTEMPTS = 5
WAIT = timedelta(minutes=15)


class AttemptLimiter:
    """Counts wrong passwords in memory. Enough for one server; more would need a shared store."""

    def __init__(self) -> None:
        self._attempts: dict[str, list[datetime]] = defaultdict(list)
        self._lock = Lock()

    def start(self, key: str) -> None:
        """Counts before the password is checked, so parallel guesses can't slip through."""
        now = datetime.now(UTC)
        with self._lock:
            for other in list(self._attempts):
                recent = [at for at in self._attempts[other] if now - at < WAIT]
                if recent:
                    self._attempts[other] = recent
                else:
                    del self._attempts[other]
            if len(self._attempts[key]) >= MAX_ATTEMPTS:
                raise AppError(
                    429, "too_many_attempts", "Too many tries. Wait 15 minutes, then try again."
                )
            self._attempts[key].append(now)

    def clear(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


def normal_email(email: str) -> str:
    return email.strip().lower()


def _hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def _actor(account: Account) -> Actor:
    return Actor(
        account_id=account.id,
        employee_id=account.employee_id,
        name=account.employee.name,
        email=account.email,
        role=account.role,
        must_change_password=account.must_change_password,
    )


def sign_in(
    session: Session, limiter: AttemptLimiter, email: str, password: str, address: str
) -> tuple[Actor, str]:
    """Returns the person and the secret for their cookie."""
    email = normal_email(email)
    key = f"{address} {email}"
    limiter.start(key)

    account = session.scalar(
        select(Account).where(Account.email == email).options(joinedload(Account.employee))
    )
    right_password = passwords.matches(password, account.password_hash if account else None)
    if account is None or not right_password or not account.active:
        reason = "unknown email" if account is None else "wrong password"
        if account and right_password:
            reason = "account is off"
        audit.add(
            session,
            "sign_in",
            AuditResult.DENIED,
            record_type="account",
            record_id=account.id if account else None,
            reason=reason,
        )
        session.commit()
        raise AppError(401, "wrong_credentials", "That email and password don't match.")

    limiter.clear(key)
    now = datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    session.execute(
        delete(SignInSession).where(
            SignInSession.account_id == account.id, SignInSession.expires_at <= now
        )
    )
    session.add(
        SignInSession(
            token_hash=_hash(token), account_id=account.id, expires_at=now + SESSION_LENGTH
        )
    )
    audit.add(
        session,
        "sign_in",
        AuditResult.ALLOWED,
        actor_id=account.employee_id,
        record_type="account",
        record_id=account.id,
    )
    actor = _actor(account)
    session.commit()
    return actor, token


def who_is(session: Session, token: str | None) -> Actor:
    """Read on every request, so a new role or a switched-off account counts at once."""
    account = None
    if token:
        account = session.scalar(
            select(Account)
            .join(SignInSession, SignInSession.account_id == Account.id)
            .where(
                SignInSession.token_hash == _hash(token),
                SignInSession.expires_at > datetime.now(UTC),
                Account.active,
            )
            .options(joinedload(Account.employee))
        )
    if account is None:
        raise AppError(401, "not_signed_in", "Please sign in.")
    return _actor(account)


def sign_out(session: Session, actor: Actor, token: str) -> None:
    session.execute(delete(SignInSession).where(SignInSession.token_hash == _hash(token)))
    audit.add(
        session,
        "sign_out",
        AuditResult.ALLOWED,
        actor_id=actor.employee_id,
        record_type="account",
        record_id=actor.account_id,
    )
    session.commit()


def end_sessions(session: Session, account: Account, keep_token: str | None = None) -> None:
    ended = delete(SignInSession).where(SignInSession.account_id == account.id)
    if keep_token:
        ended = ended.where(SignInSession.token_hash != _hash(keep_token))
    session.execute(ended)


def change_password(session: Session, actor: Actor, token: str, current: str, new: str) -> None:
    account = session.get_one(Account, actor.account_id)
    if not passwords.matches(current, account.password_hash):
        raise invalid({"current_password": "This isn't your current password."})
    if len(new) < passwords.MIN_LENGTH:
        raise invalid({"new_password": f"Use at least {passwords.MIN_LENGTH} characters."})
    if new == current:
        raise invalid({"new_password": "Choose a password you aren't using now."})

    account.password_hash = passwords.hash_password(new)
    account.must_change_password = False
    end_sessions(session, account, keep_token=token)
    audit.add(
        session,
        "account.change_password",
        AuditResult.ALLOWED,
        actor_id=actor.employee_id,
        record_type="account",
        record_id=account.id,
    )
    session.commit()
