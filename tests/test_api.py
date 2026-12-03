from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health_service_name(client):
    response = client.get("/health")

    assert response.json()["service"] == "data-ingestion-service"


def test_metrics_endpoint(client):
    response = client.get("/metrics")

    assert response.status_code == 200

    data = response.json()

    assert "minute_metrics" in data
    assert "hour_metrics" in data
    
def test_ready_endpoint(client):
    response = client.get("/ready")

    assert response.status_code == 200

    data = response.json()

    assert "status" in data
    assert "database" in data

def test_event(client):
    event_data = {
        "event_id": f"test_event_{uuid4()}",
        "tenant_id": "test_tenant",
        "source": "test",
        "event_type": "test_type",
        "timestamp": "2023-01-01T00:00:00Z"
    }

    response = client.post("/events", json=event_data)

    assert response.status_code == 201
    assert response.json()["message"] == "Event created successfully"
    
def test_bulk_events(client):
    bulk_event_data = {
        "events": [
            {
                "event_id": f"test_event_{uuid4()}",
                "tenant_id": "test_tenant",
                "source": "test",
                "event_type": "test_type",
                "timestamp": "2023-01-01T00:00:00Z"
            },
            {
                "event_id": f"test_event_{uuid4()}",
                "tenant_id": "test_tenant",
                "source": "test",
                "event_type": "test_type",
                "timestamp": "2023-01-01T00:00:00Z"
            }
        ]
    }

    response = client.post("/events/bulk", json=bulk_event_data)

    assert response.status_code == 200
    assert response.json()["message"] == "Bulk ingestion completed successfully"
    
def test_get_events(client):
    response = client.get("/events", params={"tenant_id": "test_tenant"})

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data["events"], list)