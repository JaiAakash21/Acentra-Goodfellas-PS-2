import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from tests.conftest import task_by_title

COORD = {"X-User-Id": "USR-1002", "X-Role": "COORDINATOR"}


@pytest.fixture
def test_client():
    return TestClient(app)


def test_voice_call_trigger_dry_run(test_client, store):
    """Test voice call trigger with dry_run=True for an active appointment task."""
    t = task_by_title(store, "Cardiology follow-up")
    task_id = t["task_id"]

    res = test_client.post(
        f"/api/v1/tasks/{task_id}/voice-call?dry_run=true",
        json={"phone": "8825816124"},
        headers=COORD,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["success"] is True
    assert data["task_id"] == task_id
    assert data["status"] == "initiated"
    assert data["phone"] == "+918825816124"
    assert "https://" in data["callback_url"]


def test_voice_call_duplicate_protection(test_client, store):
    """Test that immediate duplicate call clicks are rejected with 409."""
    t = task_by_title(store, "Cardiology follow-up")
    task_id = t["task_id"]

    # First call succeeds
    res1 = test_client.post(
        f"/api/v1/tasks/{task_id}/voice-call?dry_run=true",
        json={"phone": "8825816124"},
        headers=COORD,
    )
    # Immediate second call is rejected
    res2 = test_client.post(
        f"/api/v1/tasks/{task_id}/voice-call?dry_run=true",
        json={"phone": "8825816124"},
        headers=COORD,
    )
    assert res2.status_code == 409
    assert "already being initiated" in res2.json()["error"]["message"]


def test_voice_call_nonexistent_task(test_client):
    """Test that a non-existent task returns 404."""
    res = test_client.post(
        "/api/v1/tasks/TASK-NONEXISTENT/voice-call?dry_run=true",
        json={"phone": "8825816124"},
        headers=COORD,
    )
    assert res.status_code == 404
    assert "No active appointment task" in res.json()["error"]["message"]
