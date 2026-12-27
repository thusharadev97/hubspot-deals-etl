# Testing Guide

24 tests, no live credentials or DB required.

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    pytest tests/ -v

## Coverage
- test_hubspot_api_service.py (11): missing token, Bearer auth,
  default properties, limit clamp, cursor param, JSON parse,
  4xx, 5xx, invalid JSON, 429 retry config, validate_connection
- test_data_source.py (4): _transform_deal flatten, pagination
  across 3 pages, stops when no paging
- test_app.py (9): index, /health 200 & 503, /pipeline/info,
  /sync 503 (no token), 400 (bad properties/archived), /sync/status

## Manual duplicate check
    curl -X POST http://localhost:5200/sync   # first
    curl -X POST http://localhost:5200/sync   # second
    # SELECT COUNT(*) must STILL be 5
