from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_homepage_displays_host_information(monkeypatch):
    monkeypatch.setenv("APP_HOSTNAME", "test-node")
    monkeypatch.setenv("APP_HOST_IP", "192.0.2.10")
    monkeypatch.setenv("AUTHOR", "Test Author")

    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "test-node" in response.text
    assert "192.0.2.10" in response.text
    assert "Test Author" in response.text


def test_homepage_escapes_environment_values(monkeypatch):
    monkeypatch.setenv("APP_HOSTNAME", "<script>alert(1)</script>")
    monkeypatch.setenv("APP_HOST_IP", "192.0.2.11")
    monkeypatch.setenv("AUTHOR", "A & B")

    response = client.get("/")

    assert response.status_code == 200
    assert "<script>" not in response.text
    assert "&lt;script&gt;" in response.text
    assert "A &amp; B" in response.text


def test_health_endpoints():
    for endpoint, expected in (
        ("/health", {"status": "ok"}),
        ("/health/live", {"status": "alive"}),
        ("/health/ready", {"status": "ready"}),
    ):
        response = client.get(endpoint)
        assert response.status_code == 200
        assert response.json() == expected


def test_metrics_endpoint_exposes_http_metrics():
    client.get("/health/live")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds" in response.text
    assert "http_requests_in_progress" in response.text
