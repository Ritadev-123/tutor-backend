from fastapi.testclient import TestClient


def test_root_and_health_endpoints(client: TestClient) -> None:
    root_res = client.get("/")
    assert root_res.status_code == 200

    health_res = client.get("/health")
    assert health_res.status_code == 200
    data = health_res.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
