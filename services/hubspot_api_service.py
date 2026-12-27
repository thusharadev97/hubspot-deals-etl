"""HubSpot Deals API client with cursor pagination and retries."""
import logging
import os

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://api.hubapi.com"
DEFAULT_PROPERTIES = [
    "dealname", "amount", "dealstage", "pipeline", "closedate",
    "createdate", "hs_lastmodifieddate", "description", "hubspot_owner_id",
]


class HubSpotAPIError(Exception):
    """Raised when the HubSpot API returns an error or bad payload."""


class HubSpotDealsClient:
    def __init__(self, access_token=None, base_url=None, timeout=(10, 60)):
        self.access_token = access_token or os.getenv("HUBSPOT_ACCESS_TOKEN")
        if not self.access_token:
            raise HubSpotAPIError("HUBSPOT_ACCESS_TOKEN is not configured.")
        self.base_url = (base_url or os.getenv("HUBSPOT_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
            "User-Agent": "hubspot-deals-etl/1.0",
        })
        retry = Retry(
            total=5, connect=3, read=3, status=5, backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"], respect_retry_after_header=True,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def get_deals(self, limit=100, after=None, properties=None, archived=False):
        params = {
            "limit": min(max(int(limit), 1), 100),
            "archived": str(bool(archived)).lower(),
            "properties": ",".join(properties or DEFAULT_PROPERTIES),
        }
        if after:
            params["after"] = after
        response = self.session.get(
            f"{self.base_url}/crm/v3/objects/deals",
            params=params, timeout=self.timeout,
        )
        if not response.ok:
            logger.error("HubSpot API request failed: HTTP %s", response.status_code)
            raise HubSpotAPIError(
                f"HubSpot API returned HTTP {response.status_code}: {response.text[:200]}"
            )
        try:
            return response.json()
        except ValueError as exc:
            raise HubSpotAPIError("HubSpot API returned invalid JSON.") from exc

    def validate_connection(self):
        data = self.get_deals(limit=1, properties=["dealname"])
        return {"connected": True, "sample_records": len(data.get("results", []))}

    def close(self):
        self.session.close()
