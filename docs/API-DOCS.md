# API Reference

Base URL: `http://localhost:5200`

All responses are JSON. Errors include a safe `error` field — no stack
traces, no credentials.

## GET /health

Returns service + database connectivity.

    200 OK
    {"status":"healthy","database":"connected","service":"hubspot-deals-etl"}

    503 Service Unavailable
    {"status":"unhealthy","database":"unavailable"}

`/api/v1/health` is an alias.

## POST /api/v1/hubspot/validate

Fetches 1 HubSpot deal to validate token, scope, and network.

    200 OK
    {"connected": true, "sample_records": 1}

    502 Bad Gateway
    {"connected": false, "error": "HubSpot API returned HTTP 401: ..."}

## POST /sync

Runs a full HubSpot Deals extraction. Uses DLT merge on `id` so
re-runs do not duplicate rows.

Optional body:

    {"properties": ["dealname", "amount"], "archived": false}

    200 OK
    {"status":"completed","records_loaded":5,
     "pipeline":"hubspot_deals","dataset":"hubspot_deals_data"}

    400 Bad Request       – invalid body
    409 Conflict          – another sync is already running
    503 Service Unavailable – HUBSPOT_ACCESS_TOKEN not set
    502 Bad Gateway       – HubSpot or DLT error

## GET /sync/status

Returns the last sync snapshot (in-memory, per gunicorn worker).

    {"status":"completed",
     "started_at":"2026-12-27T12:28:28+00:00",
     "completed_at":"2026-12-27T12:28:32+00:00",
     "records_loaded":5,
     "error":null}

Aliases: `/api/v1/sync/status`, `/api/v1/scan/statistics`.

## GET /api/v1/pipeline/info

Static DLT pipeline metadata:

    {"pipeline_name":"hubspot_deals",
     "dataset_name":"hubspot_deals_data",
     "destination_type":"postgres",
     "supports_cursor_pagination":true,
     "supports_merge":true,
     "primary_key":"id"}

## Error model

Every error: `{"error": "<safe message>"}`. Never includes tokens,
passwords, stack traces, or full upstream response bodies.
