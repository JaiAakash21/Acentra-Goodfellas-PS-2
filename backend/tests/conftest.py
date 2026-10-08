import os

os.environ["STORE_BACKEND"] = "memory"
os.environ["AUTH_MODE"] = "dev"
os.environ["VOICE_WEBHOOK_KEY"] = "test-key"

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import MemoryStore, set_store
from scripts.seed_demo_data import seed

PATIENT = {"X-User-Id": "USR-1001"}
OTHER = {"X-User-Id": "USR-1002"}
COORD = {"X-User-Id": "USR-2001"}
REVIEWER = {"X-User-Id": "USR-3001"}
ADMIN = {"X-User-Id": "USR-9001"}


@pytest.fixture()
def store():
    s = MemoryStore()
    seed(s)
    set_store(s)
    return s


@pytest.fixture()
def client(store):
    return TestClient(app)


def task_by_title(store, title):
    return next(t for t in store.list("tasks", {"case_id": "CASE-1001"}) if t["title"] == title)
