"""Tests for services.hubspot_api_service."""
from unittest.mock import Mock, patch

import pytest

from services.hubspot_api_service import (
    DEFAULT_PROPERTIES,
    HubSpotAPIError,
    HubSpotDealsClient,
)


def _mock_response(status_code=200, json_data=None, text=""):
    resp = Mock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.text = text or (str(json_data) if json_data else "")
    if json_data is not None:
        resp.json.return_value = json_data
    else:
        resp.json.side_effect = ValueError("no json")
    return resp


def test_missing_token_raises(monkeypatch):
    monkeypatch.delenv("HUBSPOT_ACCESS_TOKEN", raising=False)
    with pytest.raises(HubSpotAPIError, match="HUBSPOT_ACCESS_TOKEN"):
        HubSpotDealsClient(access_token="")


def test_get_deals_sends_bearer_token():
    client = HubSpotDealsClient(access_token="test-token-123")
    assert client.session.headers["Authorization"] == "Bearer test-token-123"
    client.close()


def test_get_deals_uses_default_properties():
    client = HubSpotDealsClient(access_token="test-token")
    with patch.object(client.session, "get") as mock_get:
        mock_get.return_value = _mock_response(200, {"results": []})
        client.get_deals()
    params = mock_get.call_args.kwargs["params"]
    assert params["properties"] == ",".join(DEFAULT_PROPERTIES)
    client.close()


def test_get_deals_clamps_limit():
    client = HubSpotDealsClient(access_token="test-token")
    with patch.object(client.session, "get") as mock_get:
        mock_get.return_value = _mock_response(200, {"results": []})
        client.get_deals(limit=500)
    assert mock_get.call_args.kwargs["params"]["limit"] == 100
    client.close()


def test_get_deals_includes_cursor():
    client = HubSpotDealsClient(access_token="test-token")
    with patch.object(client.session, "get") as mock_get:
        mock_get.return_value = _mock_response(200, {"results": []})
        client.get_deals(after="cursor-abc")
    assert mock_get.call_args.kwargs["params"]["after"] == "cursor-abc"
    client.close()


def test_get_deals_parses_response():
    client = HubSpotDealsClient(access_token="test-token")
    payload = {"results": [{"id": "1", "properties": {"dealname": "X"}}]}
    with patch.object(client.session, "get", return_value=_mock_response(200, payload)):
        data = client.get_deals()
    assert data["results"][0]["id"] == "1"
    client.close()


def test_get_deals_raises_on_4xx():
    client = HubSpotDealsClient(access_token="test-token")
    with patch.object(
        client.session,
        "get",
        return_value=_mock_response(401, text="unauthorized"),
    ):
        with pytest.raises(HubSpotAPIError, match="HTTP 401"):
            client.get_deals()
    client.close()


def test_get_deals_raises_on_5xx():
    client = HubSpotDealsClient(access_token="test-token")
    with patch.object(
        client.session,
        "get",
        return_value=_mock_response(503, text="service unavailable"),
    ):
        with pytest.raises(HubSpotAPIError, match="HTTP 503"):
            client.get_deals()
    client.close()


def test_get_deals_raises_on_invalid_json():
    client = HubSpotDealsClient(access_token="test-token")
    bad = _mock_response(200, text="not json")
    bad.json.side_effect = ValueError("invalid")
    with patch.object(client.session, "get", return_value=bad):
        with pytest.raises(HubSpotAPIError, match="invalid JSON"):
            client.get_deals()
    client.close()


def test_retry_config_handles_429():
    client = HubSpotDealsClient(access_token="test-token")
    adapter = client.session.get_adapter("https://api.hubapi.com")
    assert 429 in adapter.max_retries.status_forcelist
    assert adapter.max_retries.respect_retry_after_header is True
    client.close()


def test_validate_connection():
    client = HubSpotDealsClient(access_token="test-token")
    with patch.object(
        client.session,
        "get",
        return_value=_mock_response(200, {"results": [{"id": "1"}]}),
    ):
        result = client.validate_connection()
    assert result["connected"] is True
    assert result["sample_records"] == 1
    client.close()
