"""
status_dev.py - the "Status (dev)" tab's backend. Richer per-resource cards
using only the essential fields defined in config.py's RESOURCES[...]["fields"].

Deliberately separate from status.py (the ORIGINAL Status tab): different
table (resource_status_detailed), different endpoints (/refresh-status-dev,
/status-dev), different query function (detailed_status_query). Nothing here
can touch or break the original Status tab. Once this is solid, migrate the
good parts into status.py.
"""

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter

from .. import config, db
from ..law_client import get_client, iter_tables, row_as_dict
from ..resource_queries import detailed_status_query

router = APIRouter()


@router.post("/refresh-status-dev")
def refresh_status_dev():
    client = get_client()
    captured_at = datetime.now(timezone.utc).isoformat()
    results = []

    for resource in config.RESOURCES:
        query = detailed_status_query(resource)
        row_dict = None
        try:
            response = client.query_workspace(
                workspace_id=config.WORKSPACE_ID,
                query=query,
                timespan=timedelta(days=90),
            )
            for table in iter_tables(response):
                if table.rows:
                    row_dict = row_as_dict(table, table.rows[0])
                break
        except Exception as exc:
            print(f"  -> detailed status query failed for {resource['name']}: {exc}")

        snapshot_json = json.dumps(row_dict, default=str) if row_dict else None
        db.upsert_detailed_status(
            resource_name=resource["name"],
            resource_type=resource["type"],
            snapshot_json=snapshot_json,
            captured_at=captured_at,
        )
        results.append({"resource_name": resource["name"], "found_data": row_dict is not None})

    return {"refreshed": results, "captured_at": captured_at}


@router.get("/status-dev")
def status_dev():
    rows = db.query_dicts(f"SELECT * FROM {config.STATUS_DETAILED_TABLE} ORDER BY resource_name")
    for row in rows:
        row["snapshot"] = json.loads(row["snapshot_json"]) if row.get("snapshot_json") else None
    return {"count": len(rows), "resources": rows}
