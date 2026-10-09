"""Shared field types.

`EmailAddress` validates the shape of an address and normalises case. It does
deliberately *not* apply deliverability or special-use-domain rules: those
would reject valid internal addresses, and the demo accounts intentionally use
the non-routable `carebridge.local` domain so they cannot reach a real inbox.
"""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import AfterValidator, Field

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$")


def _normalise_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not _EMAIL_RE.match(cleaned):
        raise ValueError("Not a valid email address.")
    local, _, domain = cleaned.partition("@")
    if len(local) > 64 or len(domain) > 190:
        raise ValueError("Email address is too long.")
    return cleaned


EmailAddress = Annotated[
    str, Field(min_length=5, max_length=255), AfterValidator(_normalise_email)
]
