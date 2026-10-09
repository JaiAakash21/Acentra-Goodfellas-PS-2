"""Argon2id password hashing and password policy."""

from __future__ import annotations

import re

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# Argon2id with deliberately modest cost so local dev/test stay fast while
# remaining well above the "plain hash" bar. Tune time_cost up in production.
_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=64 * 1024,
    parallelism=2,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)

MIN_PASSWORD_LENGTH = 10

# Base words that make a password guessable no matter what is appended to it.
# Matched as substrings, because "password12" is no stronger than "password".
# Deliberately limited to generic dictionary passwords. Domain nouns such as
# "patient" or "hospital" are not listed: in a long passphrase they carry real
# entropy, and rejecting them would block sensible choices for no gain.
_WEAK_BASE_WORDS = (
    "password", "passwd", "qwerty", "asdfgh", "zxcvbn", "letmein", "welcome",
    "iloveyou", "monkey", "dragon", "sunshine", "princess", "football",
    "baseball", "superman", "trustno1", "changeme", "secret",
)

# Runs like "12345" or "aaaa" add length without adding entropy.
_SEQUENTIAL_RUN = re.compile(
    r"(?:0123|1234|2345|3456|4567|5678|6789|7890|abcd|bcde|cdef|defg|efgh)",
    re.IGNORECASE,
)
_REPEATED_RUN = re.compile(r"(.)\1{3,}")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        _hasher.verify(password_hash, password)
        return True
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def validate_password_policy(password: str) -> list[str]:
    """Return a list of human-readable policy violations (empty == OK)."""
    issues: list[str] = []
    lowered = password.lower()

    if len(password) < MIN_PASSWORD_LENGTH:
        issues.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if not re.search(r"[A-Za-z]", password):
        issues.append("Password must contain a letter.")
    if not re.search(r"\d", password):
        issues.append("Password must contain a digit.")

    weak = next((word for word in _WEAK_BASE_WORDS if word in lowered), None)
    if weak is not None:
        issues.append(
            f"Password contains the common word '{weak}'. Adding digits to a "
            "guessable word does not make it harder to guess."
        )

    if _SEQUENTIAL_RUN.search(password):
        issues.append("Password contains a sequential run such as '1234' or 'abcd'.")
    if _REPEATED_RUN.search(password):
        issues.append("Password repeats the same character four or more times.")

    return issues
