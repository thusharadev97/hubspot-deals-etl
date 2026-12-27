"""HubSpot Deals ETL Flask application."""
import logging
import os
import threading
from datetime import datetime, timezone

import dlt
from flask import Flask, jsonify, request
from sqlalchemy import create_engine, text

from services.data_source import create_deals_source
from services.hubspot_api_service import (
    DEFAULT_PROPERTIES, HubSpotAPIError, HubSpotDealsClient,
)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

DATASET_NAME = os.getenv("DLT_DATASET_NAME", "hubspot_deals_data")
PIPELINE_NAME = os.getenv("DLT_PIPELINE_NAME", "hubspot_deals")

app = Flask(__name__)
_sync_lock = threading.Lock()
_last_sync = {
    "status": "never_run", "started_at": None, "completed_at": None,
    "records_loaded": 0, "error": None,
}


def _get_engine():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL is not configured.")
    # SQLAlchemy 2.1 defaults to psycopg (v3) for `postgresql://` URLs.
    # We ship psycopg2-binary only, so force the psycopg2 dialect here.
    # DATABASE_URL itself stays as `postgresql://...` because DLT's
    # postgres destination expects that scheme.
    if db_url.startswith("postgresql://"):
        db_url = "postgresql+psycopg2://" + db_url[len("postgresql://"):]
    elif db_url.startswith("postgres://"):
        db_url = "postgresql+psycopg2://" + db_url[len("postgres://"):]
    return create_engine(db_url, pool_pre_ping=True)


def _count_deals():
    with _get_engine().connect() as conn:
        sql = text(f'SELECT COUNT(*) FROM "{DATASET_NAME}".hubspot_deals')
        return int(conn.execute(sql).scalar() or 0)


@app.get("/")
def index():
    return jsonify({"service": "hubspot-deals-etl", "version": "1.0.0", "status": "running"})


@app.get("/health")
@app.get("/api/v1/health")
def health():
    try:
        with _get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return jsonify({"status": "healthy", "database": "connected", "service": "hubspot-deals-etl"}), 200
    except Exception:
        logger.exception("Health check failed")
        return jsonify({"status": "unhealthy", "database": "unavailable"}), 503


@app.get("/api/v1/pipeline/info")
def pipeline_info():
    return jsonify({
        "pipeline_name": PIPELINE_NAME,
        "destination_type": "postgres",
        "dataset_name": DATASET_NAME,
        "source_type": "HubSpot CRM Deals API",
        "source_endpoint": "/crm/v3/objects/deals",
        "supports_cursor_pagination": True,
        "supports_merge": True,
        "primary_key": "id",
    })


@app.get("/api/v1/scan/statistics")
@app.get("/sync/status")
@app.get("/api/v1/sync/status")
def sync_status():
    return jsonify(_last_sync)


@app.post("/sync")
@app.post("/api/v1/sync")
def sync_deals():
    global _last_sync
    if not os.getenv("HUBSPOT_ACCESS_TOKEN"):
        return jsonify({"error": "HUBSPOT_ACCESS_TOKEN is not configured."}), 503
    body = request.get_json(silent=True) or {}
    properties = body.get("properties", DEFAULT_PROPERTIES)
    archived = body.get("archived", False)
    if not isinstance(properties, list) or not properties:
        return jsonify({"error": "properties must be a non-empty list."}), 400
    if not all(isinstance(p, str) for p in properties):
        return jsonify({"error": "Each property name must be a string."}), 400
    if not isinstance(archived, bool):
        return jsonify({"error": "archived must be a boolean."}), 400
    if not _sync_lock.acquire(blocking=False):
        return jsonify({"status": "conflict", "error": "A sync is already in progress."}), 409
    _last_sync = {
        "status": "running", "started_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None, "records_loaded": 0, "error": None,
    }
    try:
        pipeline = dlt.pipeline(
            pipeline_name=PIPELINE_NAME,
            destination=dlt.destinations.postgres(credentials=os.getenv("DATABASE_URL")),
            dataset_name=DATASET_NAME,
        )
        source = create_deals_source(
            properties=properties, archived=archived,
            tenant_id=os.getenv("HUBSPOT_TENANT_ID", "default"),
        )
        pipeline.run(source)
        loaded = _count_deals()
        _last_sync.update({
            "status": "completed", "completed_at": datetime.now(timezone.utc).isoformat(),
            "records_loaded": loaded, "error": None,
        })
        return jsonify({"status": "completed", "records_loaded": loaded,
                        "pipeline": PIPELINE_NAME, "dataset": DATASET_NAME}), 200
    except Exception as exc:
        logger.exception("HubSpot Deals extraction failed")
        _last_sync.update({
            "status": "failed", "completed_at": datetime.now(timezone.utc).isoformat(),
            "error": str(exc)[:500],
        })
        return jsonify({"status": "failed", "error": str(exc)[:500]}), 502
    finally:
        _sync_lock.release()


@app.post("/api/v1/hubspot/validate")
def validate_hubspot():
    try:
        client = HubSpotDealsClient()
        try:
            result = client.validate_connection()
        finally:
            client.close()
        return jsonify(result), 200
    except HubSpotAPIError as exc:
        return jsonify({"connected": False, "error": str(exc)[:500]}), 502
    except Exception:
        logger.exception("HubSpot validation failed")
        return jsonify({"connected": False, "error": "Connection validation failed."}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5200")), debug=False)
