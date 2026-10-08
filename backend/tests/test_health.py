def test_health_check(client):
    """Test root /health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "ok")
    assert "backend" in data or "service" in data
    assert "database" in data or "version" in data


def test_api_v1_health_check(client):
    """Test /api/v1/health endpoint."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "ok")


def test_firebase_health_check(client):
    """Test /api/v1/integrations/firebase/health endpoint."""
    response = client.get("/api/v1/integrations/firebase/health")
    assert response.status_code == 200
    data = response.json()
    assert "firebase_enabled" in data
    assert "firestore_available" in data
    assert "auth_available" in data
    assert data["firestore_available"] is True


def test_root_endpoint(client):
    """Test root informational endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "operational"
