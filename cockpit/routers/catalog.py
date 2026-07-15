"""
catalog.py - "what are we even pulling?" This is the single place a human (or
the frontend Data Catalog page) can see, per resource: what it is, why we pull
it, the essential fields we've deliberately restricted to, and the literal
KQL being run for both ingestion and each status flavor -- generated from the
exact same functions the routers call, so it can never drift out of sync.
"""

from fastapi import APIRouter

from .. import config
from ..resource_queries import status_query, incremental_query, detailed_status_query

router = APIRouter()


@router.get("/catalog")
def catalog():
    entries = []
    for resource in config.RESOURCES:
        entries.append({
            "name": resource["name"],
            "type": resource["type"],
            "table": resource["table"],
            "description": resource.get("description", ""),
            "detail_column": resource.get("detail_column"),
            "fields": resource.get("fields", []),
            "status_query": status_query(resource),
            "ingestion_query_example": incremental_query(
                resource, since_iso="<last watermark, or a lookback window on first run>"
            ),
            "detailed_status_query": detailed_status_query(resource),
        })
    return {"count": len(entries), "resources": entries}
