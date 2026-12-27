"""Tests for services.data_source."""
from unittest.mock import MagicMock, patch

from services import data_source
from services.data_source import _transform_deal, create_deals_source


def test_transform_deal_flattens_properties():
    record = {
        "id": "999",
        "properties": {"dealname": "Test Deal", "amount": "100000"},
        "createdAt": "2026-01-01T00:00:00Z",
        "updatedAt": "2026-01-02T00:00:00Z",
        "archived": False,
    }
    row = _transform_deal(record, "tenant-abc", "2026-01-03T00:00:00Z")
    assert row["id"] == "999"
    assert row["dealname"] == "Test Deal"
    assert row["amount"] == "100000"
    assert row["_tenant_id"] == "tenant-abc"
    assert row["_source_id"] == "999"
    assert row["_extracted_at"] == "2026-01-03T00:00:00Z"
    assert row["properties"] == record["properties"]


def test_transform_deal_handles_missing_properties():
    row = _transform_deal({"id": "1"}, "t", "now")
    assert row["properties"] == {}
    assert row["archived"] is False


def test_source_paginates_across_multiple_pages():
    pages = [
        {
            "results": [{"id": "1", "properties": {"dealname": "A"}}],
            "paging": {"next": {"after": "cursor-1"}},
        },
        {
            "results": [{"id": "2", "properties": {"dealname": "B"}}],
            "paging": {"next": {"after": "cursor-2"}},
        },
        {"results": [{"id": "3", "properties": {"dealname": "C"}}]},
    ]
    mock_client = MagicMock()
    mock_client.get_deals.side_effect = pages

    with patch.object(data_source, "HubSpotDealsClient", return_value=mock_client):
        source = create_deals_source(properties=["dealname"])
        resource = list(source.resources.values())[0]
        records = list(resource)

    assert [r["id"] for r in records] == ["1", "2", "3"]
    assert mock_client.get_deals.call_count == 3
    mock_client.close.assert_called_once()


def test_source_stops_when_no_paging():
    mock_client = MagicMock()
    mock_client.get_deals.return_value = {
        "results": [{"id": "1", "properties": {}}],
    }
    with patch.object(data_source, "HubSpotDealsClient", return_value=mock_client):
        source = create_deals_source()
        resource = list(source.resources.values())[0]
        records = list(resource)
    assert len(records) == 1
    assert mock_client.get_deals.call_count == 1
