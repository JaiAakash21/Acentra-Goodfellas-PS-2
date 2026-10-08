import sys
import os

# Ensure backend and project root are in sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
root_dir = os.path.abspath(os.path.join(backend_dir, ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

os.environ["STORE_BACKEND"] = "memory"
os.environ["AUTH_MODE"] = "dev"
os.environ["VOICE_WEBHOOK_KEY"] = "test-key"
<<<<<<< HEAD
# Provider credential is a gitignored secret (.env). Tests must not depend on it:
# supply a placeholder so live-path code reaches the (mocked) provider call.
os.environ.setdefault("VOICE_CALL_API_ID", "test-provider-api-id")
=======
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

import pytest
from fastapi.testclient import TestClient

from backend.app.config import settings
settings.FIREBASE_ENABLED = False

from backend.app.main import app
from backend.app.integrations.firebase import _mock_firestore
from app.store import MemoryStore, set_store
from scripts.seed_demo_data import seed

PATIENT = {"X-User-Id": "USR-1001"}
OTHER = {"X-User-Id": "USR-1002"}
COORD = {"X-User-Id": "USR-2001"}
REVIEWER = {"X-User-Id": "USR-3001"}
ADMIN = {"X-User-Id": "USR-9001"}


@pytest.fixture(autouse=True)
def clean_firestore():
    """Reset both mock storage engines between tests."""
    _mock_firestore.clear()
    yield
    _mock_firestore.clear()


@pytest.fixture
def store():
    s = MemoryStore()
    seed(s)
    set_store(s)
    return s


@pytest.fixture
def client(store):
    with TestClient(app) as test_client:
        yield test_client


def task_by_title(store, title):
    return next(t for t in store.list("tasks", {"case_id": "CASE-1001"}) if t["title"] == title)


@pytest.fixture
def coordinator_headers():
    return {"Authorization": "Bearer mock:COORDINATOR:coord-01"}


@pytest.fixture
def reviewer_headers():
    return {"Authorization": "Bearer mock:REVIEWER:reviewer-01"}


@pytest.fixture
def admin_headers():
    return {"Authorization": "Bearer mock:ADMIN:admin-01"}


@pytest.fixture
def patient_headers():
    return {
        "Authorization": "Bearer mock:PATIENT:PT-TEST-1001",
        "x-patient-id": "PT-TEST-1001",
    }


@pytest.fixture
def other_patient_headers():
    return {
        "Authorization": "Bearer mock:PATIENT:PT-OTHER-9999",
        "x-patient-id": "PT-OTHER-9999",
    }
