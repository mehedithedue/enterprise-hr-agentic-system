import secrets
from functools import cache

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

MIN_LENGTH = 12
MAX_LENGTH = 128  # Hashing a huge password would keep the server busy.

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


@cache
def _hash_of_nothing() -> str:
    return hash_password(secrets.token_urlsafe())


def matches(password: str, password_hash: str | None) -> bool:
    """Without a hash this does the same slow work, so timing doesn't reveal who has an account."""
    try:
        hasher.verify(password_hash or _hash_of_nothing(), password)
    except VerificationError:
        return False
    return password_hash is not None


def new_temporary_password() -> str:
    return secrets.token_urlsafe(12)
