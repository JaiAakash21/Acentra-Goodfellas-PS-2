import threading
import time
import uuid
from typing import Any

_lock = threading.Lock()
_last = 0


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def next_sequence() -> int:
    """Strictly increasing ordering key for ledger/audit entries (server timestamps can tie)."""
    global _last
    with _lock:
        _last = max(time.time_ns(), _last + 1)
        return _last


def ok(data: Any = None, message: str = "OK") -> dict:
    return {"success": True, "data": data, "message": message}
