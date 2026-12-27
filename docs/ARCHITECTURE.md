# Architecture

## Flow
Client → Flask (app.py) → services/data_source.py (DLT source)
  → services/hubspot_api_service.py → HubSpot /crm/v3/objects/deals
  → DLT → PostgreSQL schema hubspot_deals_data

## Components
- hubspot_api_service.py: requests.Session + Bearer auth;
  urllib3.Retry (429 + Retry-After, 5xx, backoff); raises
  HubSpotAPIError on non-2xx or invalid JSON
- data_source.py: @dlt.resource(name="hubspot_deals",
  write_disposition="merge", primary_key="id"); cursor pagination
  via dlt.current.resource_state(); metadata _extracted_at /
  _source_id / _tenant_id; properties flattened + jsonb copy
- app.py: Flask routes, _sync_lock (409 on conflict), _last_sync
  snapshot, _get_engine() forces postgresql+psycopg2:// dialect

## Docker
- app: python:3.12-slim, non-root appuser, gunicorn :5200,
  HEALTHCHECK on /health, publishes only 127.0.0.1:5200
- db: postgres:16-alpine, expose-only 5432, named volume,
  pg_isready healthcheck (db never exposed to host)

## Design decisions
- Flask + DLT (kept from starter): assessment is about DLT and
  extraction correctness, not the framework
- postgresql+psycopg2:// rewrite: SQLAlchemy 2.1 defaults to
  psycopg v3, but requirements ship psycopg2-binary only
- Merge on id: idempotent /sync (verified: 5 rows after 2 runs)
- threading.Lock: simple concurrency guard per gunicorn worker
- No Redis/monitoring: out of scope for Deals ETL
