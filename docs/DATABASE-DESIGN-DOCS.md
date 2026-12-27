# PostgreSQL Data Model

DLT manages the schema. No manual DDL.
- Schema: hubspot_deals_data  |  Table: hubspot_deals
- Primary key: id (text)  |  Merge on id — idempotent re-sync

Columns: id, dealname, amount, dealstage, pipeline, closedate,
createdate, hs_lastmodifieddate, description, hubspot_owner_id,
created_at, updated_at, archived, properties (jsonb),
_extracted_at, _source_id, _tenant_id

DLT tables: _dlt_loads, _dlt_pipeline_state, _dlt_version
Verify: SELECT COUNT(*), SUM(CAST(amount AS DECIMAL))
        FROM hubspot_deals_data.hubspot_deals;
