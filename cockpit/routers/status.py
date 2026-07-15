"""
status.py - per-resource freshness + "what happened last" status.

Change-only logging: if a resource's status/detail hasn't changed since the
last check, we just bump last_checked_at instead of inserting a duplicate row.
A new row is only written when something actually changed -- that's the point
of keeping this table at all.
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter

from .. import config, db
from ..law_client import get_client, iter_tables, row_as_dict, parse_timestamp
from ..resource_queries import status_query

router = APIRouter()


@router.post("/refresh-status")
def refresh_status():
    client = get_client()
    checked_at = datetime.now(timezone.utc)
    results = []

    for resource in config.RESOURCES:
        query = status_query(resource)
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
            print(f"  -> query failed for {resource['name']}: {exc}")

        last_event_dt = parse_timestamp(row_dict.get("LastEvent")) if row_dict else None
        event_count = (row_dict.get("EventCount") or 0) if row_dict else 0
        last_detail_raw = row_dict.get("LastDetail") if row_dict else None
        last_detail = str(last_detail_raw) if last_detail_raw is not None else None

        if last_event_dt is None:
            status_value = "no_data"
        else:
            age_minutes = (checked_at - last_event_dt).total_seconds() / 60
            status_value = "reporting" if age_minutes <= config.FRESHNESS_THRESHOLD_MINUTES else "stale"

        previous = db.get_latest_status_row(resource["name"])
        unchanged = (
            previous is not None
            and previous["status"] == status_value
            and previous["last_detail"] == last_detail
        )

        if unchanged:
            db.touch_status_row(previous["id"], checked_at.isoformat())
        else:
            db.insert_status_row(
                resource_name=resource["name"],
                resource_type=resource["type"],
                last_event_at=last_event_dt.isoformat() if last_event_dt else None,
                last_detail=last_detail,
                event_count=event_count,
                status=status_value,
                checked_at_iso=checked_at.isoformat(),
            )

        results.append({
            "resource_name": resource["name"],
            "status": status_value,
            "last_detail": last_detail,
            "changed": not unchanged,
        })

    return {"refreshed": results, "checked_at": checked_at.isoformat()}


@router.get("/status")
def status():
    """Latest status row per resource -- this is what the React UI polls."""
    rows = db.query_dicts(f"""
        SELECT * FROM {config.STATUS_TABLE}
        WHERE id IN (SELECT MAX(id) FROM {config.STATUS_TABLE} GROUP BY resource_name)
        ORDER BY resource_name
    """)
    return {"count": len(rows), "resources": rows}
