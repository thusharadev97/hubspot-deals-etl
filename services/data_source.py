"""DLT source for HubSpot Deals."""
import logging
import os
from datetime import datetime, timezone

import dlt

from services.hubspot_api_service import DEFAULT_PROPERTIES, HubSpotDealsClient

logger = logging.getLogger(__name__)
MAX_PAGES = int(os.getenv("MAX_PAGES_PER_SYNC", "10000"))


def _transform_deal(record, tenant_id, extracted_at):
    properties = record.get("properties") or {}
    row = {
        "id": str(record["id"]),
        "created_at": record.get("createdAt"),
        "updated_at": record.get("updatedAt"),
        "archived": bool(record.get("archived", False)),
        "_extracted_at": extracted_at,
        "_source_id": str(record["id"]),
        "_tenant_id": tenant_id,
        "properties": properties,
    }
    for key, value in properties.items():
        if key not in row:
            row[key] = value
    return row


@dlt.resource(name="hubspot_deals", write_disposition="merge", primary_key="id")
def hubspot_deals(properties=None, archived=False, tenant_id=None):
    client = HubSpotDealsClient()
    state = dlt.current.resource_state()
    after = state.get("after")
    pages_processed = state.get("pages_processed", 0)
    tenant_id = tenant_id or os.getenv("HUBSPOT_TENANT_ID", "default")
    requested = properties or DEFAULT_PROPERTIES
    try:
        while True:
            data = client.get_deals(limit=100, after=after, properties=requested, archived=archived)
            records = data.get("results") or []
            pages_processed += 1
            extracted_at = datetime.now(timezone.utc).isoformat()
            for record in records:
                yield _transform_deal(record, tenant_id, extracted_at)
            next_after = ((data.get("paging") or {}).get("next") or {}).get("after")
            state["pages_processed"] = pages_processed
            state["after"] = next_after
            if not next_after:
                state["after"] = None
                break
            after = next_after
            if pages_processed >= MAX_PAGES:
                raise RuntimeError(f"Maximum page safety limit ({MAX_PAGES}) reached.")
    finally:
        client.close()


def create_deals_source(properties=None, archived=False, tenant_id=None):
    @dlt.source(name="hubspot_deals_source")
    def source():
        return hubspot_deals(properties=properties, archived=archived, tenant_id=tenant_id)
    return source()
