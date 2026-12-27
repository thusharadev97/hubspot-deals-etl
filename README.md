# HubSpot Deals ETL

HubSpot CRM Deals ETL built with Flask, DLT, and PostgreSQL.
Extracts deals via cursor pagination, merges into Postgres on `id`.

## Endpoints

- GET  /health — DB + service health
- POST /api/v1/hubspot/validate — validate HubSpot credentials
- POST /sync — trigger extraction
- GET  /sync/status — last sync status
- GET  /api/v1/pipeline/info — DLT pipeline metadata

## Quick start

    cp .env.example .env    # set HUBSPOT_ACCESS_TOKEN + POSTGRES_PASSWORD
    docker compose up -d --build
    curl http://localhost:5200/health
    curl -X POST http://localhost:5200/sync

## Features

- Bearer auth, cursor pagination, 429 + Retry-After, exponential backoff
- DLT merge on primary_key id — idempotent re-runs
- Docker: Python 3.12 + PostgreSQL 16, non-root user, healthchecks
- 24 pytest tests, fully mocked

## Docs

- docs/API-DOCS.md — endpoint reference
- docs/DATABASE-DESIGN-DOCS.md — schema + merge semantics
- docs/SETUP-GUIDE.md — full setup + troubleshooting
- docs/TESTING-GUIDE.md — test coverage + manual verification
- docs/ARCHITECTURE.md — components + design decisions

## Environment variables

Required: HUBSPOT_ACCESS_TOKEN, DATABASE_URL, POSTGRES_PASSWORD.
Optional: HUBSPOT_BASE_URL, HUBSPOT_TENANT_ID, PORT=5200, LOG_LEVEL=INFO,
DLT_DATASET_NAME=hubspot_deals_data, DLT_PIPELINE_NAME=hubspot_deals,
MAX_PAGES_PER_SYNC=10000.
