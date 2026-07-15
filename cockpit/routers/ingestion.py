"""
ingestion.py - the RAW layer. Pulls only NEW rows per resource (using a
watermark of the last TimeGenerated seen), tags each row with which resource
it came from, and stores the full row as JSON so nothing is lost regardless
of schema differences between resource types.

This is what fixes /pull re-inserting the same rows every time it's called.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter

from .. import config, db
from ..law_client import get_client, iter_tables, row_as_dict
from ..resource_queries import incremental_query

router = APIRouter()


@router.post("/pull")
def pull():
    """Pull only new rows (since each resource's own last watermark) for every
    configured resource, tag them, and store them."""
    client = get_client()
    pulled_at = datetime.now(timezone.utc).isoformat()
    summary = []

    for resource in config.RESOURCES:
        watermark = db.get_watermark(resource["name"])
        query = incremental_query(
            resource, since_iso=watermark, lookback_days=config.DEFAULT_LOOKBACK_DAYS
        )
        try:
            response = client.query_workspace(
                workspace_id=config.WORKSPACE_ID,
                query=query,
                timespan=timedelta(days=30),  # outer bound only -- the KQL "where" does the real filtering
            )
        except Exception as exc:
            summary.append({"resource": resource["name"], "inserted": 0, "error": str(exc)})
            continue

        inserted = 0
        max_time_generated = watermark
        for table in iter_tables(response):
            for row in table.rows:
                row_dict = row_as_dict(table, row)
                time_generated = row_dict.get("TimeGenerated")
                detail = row_dict.get(resource.get("detail_column"))
                db.insert_raw_event(
                    resource_tag=resource["name"],
                    time_generated=str(time_generated) if time_generated else None,
                    detail=str(detail) if detail is not None else None,
                    row_dict=row_dict,
                    pulled_at=pulled_at,
                )
                inserted += 1
                if time_generated and (not max_time_generated or str(time_generated) > str(max_time_generated)):
                    max_time_generated = str(time_generated)

        if max_time_generated and max_time_generated != watermark:
            db.set_watermark(resource["name"], max_time_generated)

        summary.append({"resource": resource["name"], "inserted": inserted})

    return {"pulled_at": pulled_at, "resources": summary}


@router.get("/raw-logs")
def raw_logs(limit: int = 50, resource: Optional[str] = None):
    """See the logs -- what's landed in the raw table, tagged by resource.
    Pass ?resource=<name> to filter to just one resource's rows."""
    if resource:
        rows = db.query_dicts(
            f"SELECT * FROM {config.RAW_TABLE} WHERE resource_tag = ? ORDER BY id DESC LIMIT ?",
            (resource, limit),
        )
    else:
        rows = db.query_dicts(
            f"SELECT * FROM {config.RAW_TABLE} ORDER BY id DESC LIMIT ?", (limit,)
        )
    return {"count": len(rows), "rows": rows}
