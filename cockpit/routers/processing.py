"""
processing.py - the CLEANED layer: one clear, current summary row per resource --
not a growing pile of raw group-by counts. Re-running /process REPLACES each
resource's row rather than appending, so this table stays small and readable:
just what a user actually wants to see, not the full raw detail.
"""

from datetime import datetime, timezone

from fastapi import APIRouter

from .. import config, db

router = APIRouter()


@router.post("/process")
def process():
    conn = db.get_connection()
    calculated_at = datetime.now(timezone.utc).isoformat()
    written = 0

    for resource in config.RESOURCES:
        resource_tag = resource["name"]

        cur = conn.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT detail) FROM {config.RAW_TABLE} WHERE resource_tag = ?",
            (resource_tag,),
        )
        total_events, distinct_details = cur.fetchone()

        cur = conn.execute(
            f"SELECT detail, time_generated FROM {config.RAW_TABLE} "
            f"WHERE resource_tag = ? ORDER BY time_generated DESC LIMIT 1",
            (resource_tag,),
        )
        latest = cur.fetchone()
        most_recent_detail, most_recent_time = latest if latest else (None, None)

        # Replace this resource's row instead of appending -- keeps the table at
        # one row per resource instead of growing on every /process call.
        conn.execute(f"DELETE FROM {config.PROCESSED_TABLE} WHERE resource_tag = ?", (resource_tag,))
        conn.execute(
            f"INSERT INTO {config.PROCESSED_TABLE} "
            f"(resource_tag, total_events, distinct_detail_types, most_recent_detail, most_recent_time, calculated_at) "
            f"VALUES (?, ?, ?, ?, ?, ?)",
            (resource_tag, total_events or 0, distinct_details or 0, most_recent_detail, most_recent_time, calculated_at),
        )
        written += 1

    conn.commit()
    conn.close()
    return {"resources_summarized": written, "calculated_at": calculated_at}


@router.get("/processed")
def processed(limit: int = 50):
    """One row per resource -- the clean summary a user actually wants to see,
    not the full raw detail (that's the Ingested Data page)."""
    rows = db.query_dicts(
        f"SELECT * FROM {config.PROCESSED_TABLE} ORDER BY resource_tag LIMIT ?", (limit,)
    )
    return {"count": len(rows), "rows": rows}
