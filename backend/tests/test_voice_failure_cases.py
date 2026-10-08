import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app.main import app
from tests.conftest import task_by_title

COORD = {"X-User-Id": "USR-1002", "X-Role": "COORDINATOR"}
KEY = {"X-Voice-Webhook-Key": "test-key"}


@pytest.fixture
def test_client():
    return TestClient(app)


def test_failure_missing_task(test_client):
    """Test missing task returns controlled 404 without crashing."""
    res = test_client.post(
        "/api/v1/tasks/TASK-DOES-NOT-EXIST/voice-call?dry_run=true",
        json={"phone": "8825816124"},
        headers=COORD,
    )
    assert res.status_code == 404
    data = res.json()
    assert data["success"] is False
    assert data["error"]["code"] == "NOT_FOUND"
    assert "No active appointment task is available for this call." in data["error"]["message"]


def test_failure_invalid_phone(test_client, store):
    """Test missing or invalid phone number returns 400."""
    t = task_by_title(store, "Cardiology follow-up")
    task_id = t["task_id"]

    res = test_client.post(
        f"/api/v1/tasks/{task_id}/voice-call?dry_run=true",
        json={"phone": "   "},
        headers=COORD,
    )
    assert res.status_code == 400
    data = res.json()
    assert data["success"] is False
    assert "phone number" in data["error"]["message"].lower()


def test_failure_duplicate_click(test_client, store):
    """Test immediate duplicate click returns 409 and does not trigger duplicate call."""
    t = task_by_title(store, "Cardiology follow-up")
    task_id = t["task_id"]

    res1 = test_client.post(
        f"/api/v1/tasks/{task_id}/voice-call?dry_run=true",
        json={"phone": "8825816124"},
        headers=COORD,
    )
    res2 = test_client.post(
        f"/api/v1/tasks/{task_id}/voice-call?dry_run=true",
        json={"phone": "8825816124"},
        headers=COORD,
    )
    assert res2.status_code == 409
    assert res2.json()["error"]["code"] == "CONFLICT"


def test_failure_provider_failure_handled_safely(test_client, store):
    """Test provider failure returns 502/503 without fake success message."""
    t = task_by_title(store, "Cardiology follow-up")
    task_id = t["task_id"]

    with patch.dict("os.environ", {"VOICE_CALL_API_ID": "test-api-id-123"}):
        with patch("urllib.request.urlopen", side_effect=Exception("Provider timeout")):
            res = test_client.post(
                f"/api/v1/tasks/{task_id}/voice-call?dry_run=false",
                json={"phone": "8825816124"},
                headers=COORD,
            )
            assert res.status_code in (502, 503)
            data = res.json()
            assert data["success"] is False
            assert "call completed" not in str(data).lower()


def test_failure_callback_unauthenticated(test_client, store):
    """Test that callback without auth key is rejected."""
    t = task_by_title(store, "Cardiology follow-up")
    task_id = t["task_id"]

    body = {"call_id": "CALL-9999", "status": "COMPLETED", "outcome": "CONFIRMED", "language": "ta"}
    res = test_client.post(f"/tasks/{task_id}/voice-callback", json=body)
    assert res.status_code in (401, 403)


def test_failure_callback_invalid_outcome(test_client, store):
    """Test that callback with invalid outcome returns 422."""
    t = task_by_title(store, "Cardiology follow-up")
    task_id = t["task_id"]

    body = {"call_id": "CALL-9999", "status": "COMPLETED", "outcome": "INVALID_OUTCOME", "language": "ta"}
    res = test_client.post(f"/tasks/{task_id}/voice-callback", json=body, headers=KEY)
    assert res.status_code == 422
