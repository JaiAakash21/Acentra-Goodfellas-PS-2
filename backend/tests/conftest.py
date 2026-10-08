import sys
import os

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
from fastapi.testclient import TestClient

from backend.app.config import settings
# Force Firebase disabled mode during tests so Mock Firestore is used
settings.FIREBASE_ENABLED = False

from backend.app.main import app
from backend.app.integrations.firebase import _mock_firestore


@pytest.fixture(autouse=True)
def clean_firestore():
    """Reset the mock Firestore storage between tests."""
    _mock_firestore.clear()
    yield
    _mock_firestore.clear()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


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
