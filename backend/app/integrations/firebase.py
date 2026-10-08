import os
import json
import logging
from typing import Dict, Any, Optional, List, Generator
from datetime import datetime, timezone
from backend.app.config import settings

logger = logging.getLogger(__name__)

# Global state
_firebase_initialized = False
_firestore_client = None
_auth_available = False


class MockDocSnapshot:
    """Mock Firestore Document Snapshot for local development/testing."""
    def __init__(self, doc_id: str, data: Optional[Dict[str, Any]], exists: bool, reference: Optional["MockDocReference"] = None):
        self.id = doc_id
        self._data = data
        self.exists = exists
        self.reference = reference

    def to_dict(self) -> Optional[Dict[str, Any]]:
        if not self.exists or self._data is None:
            return None
        return dict(self._data)


class MockDocReference:
    """Mock Firestore Document Reference."""
    def __init__(self, doc_id: str, collection_ref: "MockCollectionReference"):
        self.id = doc_id
        self._collection = collection_ref

    def get(self) -> MockDocSnapshot:
        store = self._collection._get_store()
        doc = store.get(self.id)
        if doc is None:
            return MockDocSnapshot(self.id, None, exists=False, reference=self)
        return MockDocSnapshot(self.id, doc, exists=True, reference=self)

    def set(self, data: Dict[str, Any], merge: bool = False) -> None:
        store = self._collection._get_store()
        existing = store.get(self.id, {}) if merge else {}
        merged = {**existing, **data}
        if "id" not in merged:
            merged["id"] = self.id
        store[self.id] = merged

    def update(self, data: Dict[str, Any]) -> None:
        store = self._collection._get_store()
        if self.id not in store:
            raise KeyError(f"Document {self.id} does not exist in {self._collection.id}")
        store[self.id].update(data)

    def delete(self) -> None:
        store = self._collection._get_store()
        if self.id in store:
            del store[self.id]

    def collection(self, subcollection_name: str) -> "MockCollectionReference":
        path = f"{self._collection.full_path}/{self.id}/{subcollection_name}"
        return MockCollectionReference(subcollection_name, path, self._collection._root_db)


class MockQuery:
    """Mock Firestore Query supporting filtering and streaming."""
    def __init__(self, collection_ref: "MockCollectionReference"):
        self._collection = collection_ref
        self._filters = []
        self._order_by_field = None
        self._descending = False
        self._limit_count = None

    def where(self, field_path: str, op_string: str, value: Any) -> "MockQuery":
        self._filters.append((field_path, op_string, value))
        return self

    def order_by(self, field_path: str, direction: str = "ASCENDING") -> "MockQuery":
        self._order_by_field = field_path
        self._descending = direction.upper() == "DESCENDING"
        return self

    def limit(self, count: int) -> "MockQuery":
        self._limit_count = count
        return self

    def stream(self) -> Generator[MockDocSnapshot, None, None]:
        store = self._collection._get_store()
        docs = []
        for doc_id, data in store.items():
            matches = True
            for field, op, val in self._filters:
                actual = data.get(field)
                if op in ("==", "=") and actual != val:
                    matches = False
                    break
                elif op == "!=" and actual == val:
                    matches = False
                    break
                elif op == "in" and actual not in val:
                    matches = False
                    break
            if matches:
                docs.append(MockDocSnapshot(doc_id, data, exists=True, reference=self._collection.document(doc_id)))

        if self._order_by_field:
            docs.sort(
                key=lambda d: str(d.to_dict().get(self._order_by_field, "")),
                reverse=self._descending,
            )

        if self._limit_count is not None:
            docs = docs[:self._limit_count]

        for doc in docs:
            yield doc


class MockCollectionReference:
    """Mock Firestore Collection Reference."""
    def __init__(self, col_id: str, full_path: str, root_db: "InMemoryFirestore"):
        self.id = col_id
        self.full_path = full_path
        self._root_db = root_db

    def _get_store(self) -> Dict[str, Dict[str, Any]]:
        return self._root_db._get_storage_for_path(self.full_path)

    def document(self, document_id: Optional[str] = None) -> MockDocReference:
        import uuid
        doc_id = document_id or str(uuid.uuid4())
        return MockDocReference(doc_id, self)

    def where(self, field_path: str, op_string: str, value: Any) -> MockQuery:
        q = MockQuery(self)
        return q.where(field_path, op_string, value)

    def order_by(self, field_path: str, direction: str = "ASCENDING") -> MockQuery:
        q = MockQuery(self)
        return q.order_by(field_path, direction)

    def limit(self, count: int) -> MockQuery:
        q = MockQuery(self)
        return q.limit(count)

    def stream(self) -> Generator[MockDocSnapshot, None, None]:
        q = MockQuery(self)
        return q.stream()


class MockBatch:
    """Mock Firestore WriteBatch supporting set()/delete() then commit()."""
    def __init__(self, root_db: "InMemoryFirestore"):
        self._root_db = root_db
        self._ops: List[tuple] = []

    def set(self, ref: MockDocReference, data: Dict[str, Any], merge: bool = False) -> "MockBatch":
        self._ops.append(("set", ref, data, merge))
        return self

    def delete(self, ref: MockDocReference) -> "MockBatch":
        self._ops.append(("delete", ref, None, False))
        return self

    def commit(self) -> List[MockDocReference]:
        touched: List[MockDocReference] = []
        for op, ref, data, merge in self._ops:
            if op == "set":
                ref.set(data, merge=merge)
            else:
                ref.delete()
            touched.append(ref)
        self._ops = []
        return touched


class InMemoryFirestore:
    """Thread-safe In-Memory Firestore simulation for zero-dependency local dev and testing."""
    def __init__(self):
        self._tables: Dict[str, Dict[str, Dict[str, Any]]] = {}

    def _get_storage_for_path(self, path: str) -> Dict[str, Dict[str, Any]]:
        if path not in self._tables:
            self._tables[path] = {}
        return self._tables[path]

    def collection(self, collection_path: str) -> MockCollectionReference:
        return MockCollectionReference(collection_path, collection_path, self)

    def batch(self) -> MockBatch:
        return MockBatch(self)

    def clear(self) -> None:
        """Reset all in-memory Firestore documents (useful in tests)."""
        self._tables.clear()


# Global Mock instance
_mock_firestore = InMemoryFirestore()
_init_error: Optional[str] = None


def init_firebase():
    """Initialize Firebase Admin SDK or prepare mock environment."""
    global _firebase_initialized, _firestore_client, _auth_available, _init_error

    if not settings.FIREBASE_ENABLED:
        logger.info("[Firebase] FIREBASE_ENABLED is False. Operating in local development/mock mode.")
        _firestore_client = _mock_firestore
        _auth_available = False
        _firebase_initialized = False
        _init_error = None
        return

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore, auth

        if not firebase_admin._apps:
            cred_path = settings.credentials_path
            if cred_path and os.path.exists(cred_path):
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred, {"projectId": settings.FIREBASE_PROJECT_ID})
            else:
                # Attempt Application Default Credentials with specified project
                firebase_admin.initialize_app(options={"projectId": settings.FIREBASE_PROJECT_ID})

        _firestore_client = firestore.client()
        _auth_available = True
        _firebase_initialized = True
        _init_error = None
        logger.info(f"[Firebase] Initialized live Firebase Admin SDK for project {settings.FIREBASE_PROJECT_ID}")
    except Exception as e:
        error_msg = str(e)
        logger.error(
            f"[Firebase] Real Firebase is enabled (FIREBASE_ENABLED=true) but initialization failed: {error_msg}. "
            "Credentials must be supplied. Will NOT silently fall back to mock mode."
        )
        _firestore_client = None
        _auth_available = False
        _firebase_initialized = False
        _init_error = error_msg


def get_db():
    """Return canonical Firestore database client (real or local mock)."""
    global _firestore_client
    if _firestore_client is None:
        init_firebase()
    if _firestore_client is None and settings.FIREBASE_ENABLED:
        raise RuntimeError(
            f"Firebase is enabled (FIREBASE_ENABLED=true) but live Firestore client failed to initialize: {_init_error}. "
            "Please provide a valid service-account key via FIREBASE_CREDENTIALS_PATH or configure GOOGLE_APPLICATION_CREDENTIALS."
        )
    return _firestore_client


def get_firebase_status() -> Dict[str, Any]:
    """Return availability status of Firebase services without exposing credentials."""
    status_info: Dict[str, Any] = {
        "firebase_enabled": bool(settings.FIREBASE_ENABLED),
        "firestore_available": bool(_firestore_client is not None and _firebase_initialized),
        "auth_available": bool(settings.FIREBASE_ENABLED and _auth_available and _firebase_initialized),
    }

    if settings.FIREBASE_ENABLED and not _firebase_initialized:
        status_info["status"] = "missing_credentials"
        status_info["missing_credentials"] = [
            "FIREBASE_CREDENTIALS_PATH (serviceAccountKey.json)",
            "GOOGLE_APPLICATION_CREDENTIALS",
        ]
        status_info["error"] = _init_error
    elif not settings.FIREBASE_ENABLED:
        status_info["mode"] = "local_mock"
        status_info["firestore_available"] = True

    return status_info


def verify_firebase_id_token(id_token: str) -> Dict[str, Any]:
    """
    Verify Firebase ID token.
    If Firebase is enabled and live, uses firebase_admin.auth.verify_id_token.
    If in local dev or testing, decodes simulated token or header claims safely.
    """
    if settings.FIREBASE_ENABLED and _auth_available:
        from firebase_admin import auth
        return auth.verify_id_token(id_token)
    
    # In mock/test mode: parse mock token or json payload
    try:
        if id_token.startswith("mock") or id_token.startswith("test"):
            # Supports formats: mock:ROLE:UID or mock-ROLE-UID
            if ":" in id_token:
                parts = id_token.split(":", 2)
            else:
                parts = id_token.split("-", 2)
            role = parts[1].upper() if len(parts) > 1 else "COORDINATOR"
            uid = parts[2] if len(parts) > 2 else "mock-user-123"
            patient_id = uid if role == "PATIENT" else None
            return {
                "uid": uid,
                "role": role,
                "email": f"{role.lower()}@carebridge.local",
                "patient_id": patient_id,
            }
        
        # Test if it's base64 or JSON
        import base64
        decoded = base64.b64decode(id_token + "==").decode("utf-8")
        data = json.loads(decoded)
        return data
    except Exception:
        # Default mock claims for local testing
        return {"uid": "mock-local-user", "role": "COORDINATOR", "email": "coordinator@carebridge.local"}
