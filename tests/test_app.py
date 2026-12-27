"""Tests for the Flask app."""
from unittest.mock import MagicMock, patch

import pytest

import app as app_module


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c


def test_index(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.get_json()["service"] == "hubspot-deals-etl"


def test_health_ok(client):
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = MagicMock()
    with patch.object(app_module, "_get_engine", return_value=mock_engine):
        resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "healthy"


def test_health_db_unavailable(client):
    mock_engine = MagicMock()
    mock_engine.connect.side_effect = Exception("DB down")
    with patch.object(app_module, "_get_engine", return_value=mock_engine):
        resp = client.get("/health")
    assert resp.status_code == 503
    assert resp.get_json()["status"] == "unhealthy"


def test_pipeline_info(client):
    resp = client.get("/api/v1/pipeline/info")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["pipeline_name"]
    assert body["supports_merge"] is True
    assert body["primary_key"] == "id"


def test_sync_missing_token(client, monkeypatch):
    monkeypatch.delenv("HUBSPOT_ACCESS_TOKEN", raising=False)
    resp = client.post("/sync", json={})
    assert resp.status_code == 503
    assert "HUBSPOT_ACCESS_TOKEN" in resp.get_json()["error"]


def test_sync_invalid_properties_type(client, monkeypatch):
    monkeypatch.setenv("HUBSPOT_ACCESS_TOKEN", "x")
    resp = client.post("/sync", json={"properties": "not-a-list"})
    assert resp.status_code == 400


def test_sync_empty_properties(client, monkeypatch):
    monkeypatch.setenv("HUBSPOT_ACCESS_TOKEN", "x")
    resp = client.post("/sync", json={"properties": []})
    assert resp.status_code == 400


def test_sync_invalid_archived(client, monkeypatch):
    monkeypatch.setenv("HUBSPOT_ACCESS_TOKEN", "x")
    resp = client.post(
        "/sync", json={"properties": ["dealname"], "archived": "yes"}
    )
    assert resp.status_code == 400


def test_sync_status_endpoint(client):
    resp = client.get("/sync/status")
    assert resp.status_code == 200
    assert "status" in resp.get_json()
