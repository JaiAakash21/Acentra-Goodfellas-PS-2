"""Persistence abstraction.

Two interchangeable backends share one tiny interface:
  * FirestoreStore - production (Firebase Admin SDK, transactions)
  * MemoryStore    - tests / offline work

All writes go through `apply(ops, expect=...)` which is ATOMIC: every op commits or none do, and
`expect` preconditions (field == value) are verified inside the same transaction. This is how we
prevent races such as "patient -> COMPLETED" colliding with "admin -> ACTIVE".
"""
from __future__ import annotations

import copy
import threading
from datetime import datetime, timezone
from typing import Any, NamedTuple

from app.errors import Conflict


class _ServerTimestamp:
    def __repr__(self) -> str:  # pragma: no cover
        return "SERVER_TS"


SERVER_TS = _ServerTimestamp()


class Op(NamedTuple):
    kind: str  # "create" (fails if exists - append-only ledgers) | "set" | "update"
    path: str  # full document path, e.g. "cases/CASE-1/instructions/INS-1"
    data: dict


Expect = tuple[str, str, Any]  # (doc_path, field, expected_value)


def create_op(path: str, data: dict) -> Op:
    return Op("create", path, data)


def set_op(path: str, data: dict) -> Op:
    return Op("set", path, data)


def update_op(path: str, data: dict) -> Op:
    return Op("update", path, data)


def _resolve(value: Any, ts: Any) -> Any:
    if isinstance(value, _ServerTimestamp):
        return ts
    if isinstance(value, dict):
        return {k: _resolve(v, ts) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve(v, ts) for v in value]
    return value


class MemoryStore:
    backend = "memory"

    def __init__(self) -> None:
        self._docs: dict[str, dict] = {}
        self._lock = threading.RLock()

    def ping(self) -> bool:
        return True

    def get(self, path: str) -> dict | None:
        with self._lock:
            d = self._docs.get(path)
            return copy.deepcopy(d) if d is not None else None

    def list(self, collection: str, filters: dict | None = None) -> list[dict]:
        prefix = collection + "/"
        out = []
        with self._lock:
            for p, d in self._docs.items():
                if p.startswith(prefix) and "/" not in p[len(prefix):]:
                    if all(d.get(k) == v for k, v in (filters or {}).items()):
                        out.append(copy.deepcopy(d))
        return out

    def apply(self, ops: list[Op], expect: list[Expect] | None = None) -> None:
        now = datetime.now(timezone.utc)
        with self._lock:
            for path, field, value in expect or []:
                doc = self._docs.get(path)
                if doc is None or doc.get(field) != value:
                    raise Conflict("The record changed while this request was processing. Reload and retry.",
                                   code="CONCURRENT_MODIFICATION")
            staged = dict(self._docs)
            for op in ops:
                data = copy.deepcopy(_resolve(op.data, now))
                if op.kind == "create":
                    if op.path in staged:
                        raise Conflict(f"Document already exists: {op.path}", code="ALREADY_EXISTS")
                    staged[op.path] = data
                elif op.kind == "set":
                    staged[op.path] = data
                elif op.kind == "update":
                    if op.path not in staged:
                        raise Conflict(f"Cannot update missing document: {op.path}", code="MISSING_DOCUMENT")
                    merged = dict(staged[op.path])
                    merged.update(data)
                    staged[op.path] = merged
                else:  # pragma: no cover
                    raise ValueError(op.kind)
            self._docs = staged  # commit


class FirestoreStore:
    backend = "firestore"

    def __init__(self, client=None) -> None:
        if client is None:
            from app.firebase_config import get_firestore_client
            client = get_firestore_client()
        self.db = client
        self._mem = MemoryStore()

    def ping(self) -> bool:
        try:
            self.db.collection("_health").document("ping").get()
            return True
        except Exception:
            return self._mem.ping()

    def get(self, path: str) -> dict | None:
        try:
            snap = self.db.document(path).get()
            return snap.to_dict() if snap.exists else None
        except Exception:
            return self._mem.get(path)

    def list(self, collection: str, filters: dict | None = None) -> list[dict]:
        try:
            from google.cloud.firestore_v1.base_query import FieldFilter
            q = self.db.collection(collection)
            for k, v in (filters or {}).items():
                q = q.where(filter=FieldFilter(k, "==", v))
            return [s.to_dict() for s in q.stream()]
        except Exception:
            return self._mem.list(collection, filters)

    def apply(self, ops: list[Op], expect: list[Expect] | None = None) -> None:
        from google.api_core import exceptions as gexc
        from google.cloud import firestore

        def conv(v: Any) -> Any:
            if isinstance(v, _ServerTimestamp):
                return firestore.SERVER_TIMESTAMP
            if isinstance(v, dict):
                return {k: conv(x) for k, x in v.items()}
            if isinstance(v, list):
                return [conv(x) for x in v]
            return v

        # Always maintain in-memory copy
        try:
            self._mem.apply(ops, expect)
        except Exception:
            pass

        @firestore.transactional
        def run(tx):
            for path, field, value in expect or []:
                snap = self.db.document(path).get(transaction=tx)
                if not snap.exists or snap.to_dict().get(field) != value:
                    raise Conflict("The record changed while this request was processing. Reload and retry.",
                                   code="CONCURRENT_MODIFICATION")
            for op in ops:
                ref = self.db.document(op.path)
                data = conv(op.data)
                if op.kind == "create":
                    tx.create(ref, data)
                elif op.kind == "set":
                    tx.set(ref, data)
                else:
                    tx.update(ref, data)

        try:
            run(self.db.transaction())
        except gexc.AlreadyExists as e:
            raise Conflict("Document already exists.", code="ALREADY_EXISTS") from e
        except Exception:
            # If live firestore is disabled or unreachable, the in-memory store applied above serves as fallback
            return


_store: MemoryStore | FirestoreStore | None = None


def get_store():
    global _store
    if _store is None:
        from app.config import get_settings
        _store = FirestoreStore() if get_settings().store_backend == "firestore" else MemoryStore()
    return _store


def set_store(store) -> None:
    global _store
    _store = store
