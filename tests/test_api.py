from fastapi.testclient import TestClient

from voltiq.api import app


def test_trip_endpoints():
    with TestClient(app) as client:
        summary = client.get("/api/summary").json()
        assert len(summary["trips"]) == 70
        assert "frames" not in summary
        assert client.get("/api/drives/a11").json()["frames"][0][0] == 0
        assert client.get("/api/drives/A88").status_code == 404


def test_scenario_validation():
    with TestClient(app) as client:
        assert client.get("/api/range?charge=90&efficiency=200").json() == {"km": 80}
        assert client.get("/api/range?charge=123&efficiency=100").status_code == 422
        assert client.get("/api/range?charge=50&efficiency=0").status_code == 422
