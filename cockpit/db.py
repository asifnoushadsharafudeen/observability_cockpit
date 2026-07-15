"""
db.py - all SQLite access goes through here. No router should import sqlite3
directly -- if you need a new query shape, add a small helper in this file so
the storage layer stays swappable (this is the file you'll replace wholesale
when you move to Azure SQL later).
"""

import json
import sqlite3

from . import config


def get_connection():
    return sqlite3.connect(config.DB_PATH)


def _table_columns(conn, table_name):
    cur = conn.execute(f"PRAGMA table_info({table_name})")
    return [row[1] for row in cur.fetchall()]


def _create_tables(conn):
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {config.RAW_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource_tag TEXT NOT NULL,
            time_generated TEXT,
            detail TEXT,
            raw_json TEXT,
            pulled_at TEXT
        )
    """)
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {config.PROCESSED_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource_tag TEXT NOT NULL,
            total_events INTEGER,
            distinct_detail_types INTEGER,
            most_recent_detail TEXT,
            most_recent_time TEXT,
            calculated_at TEXT
        )
    """)
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {config.STATUS_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource_name TEXT,
            resource_type TEXT,
            last_event_at TEXT,
            last_detail TEXT,
            event_count INTEGER,
            status TEXT,
            last_checked_at TEXT
        )
    """)
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {config.STATUS_DETAILED_TABLE} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resource_name TEXT NOT NULL UNIQUE,
            resource_type TEXT,
            snapshot_json TEXT,
            captured_at TEXT
        )
    """)
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {config.WATERMARK_TABLE} (
            resource_name TEXT PRIMARY KEY,
            last_time_generated TEXT
        )
    """)
    conn.commit()


def init_db():
    conn = get_connection()

    # Schemas have changed over time (resource tagging, per-resource detail,
    # cleaned per-resource summaries). If an older sandbox db exists with an
    # old schema, reset just the affected tables -- this is disposable test data.
    if _table_columns(conn, config.RAW_TABLE) and "resource_tag" not in _table_columns(conn, config.RAW_TABLE):
        print(f"[db] old schema detected for {config.RAW_TABLE}, resetting table (test data only)")
        conn.execute(f"DROP TABLE {config.RAW_TABLE}")

    if _table_columns(conn, config.STATUS_TABLE) and "last_detail" not in _table_columns(conn, config.STATUS_TABLE):
        print(f"[db] old schema detected for {config.STATUS_TABLE}, resetting table (test data only)")
        conn.execute(f"DROP TABLE {config.STATUS_TABLE}")

    if _table_columns(conn, config.PROCESSED_TABLE) and "resource_tag" not in _table_columns(conn, config.PROCESSED_TABLE):
        print(f"[db] old schema detected for {config.PROCESSED_TABLE}, resetting table (test data only)")
        conn.execute(f"DROP TABLE {config.PROCESSED_TABLE}")

    conn.commit()
    _create_tables(conn)
    conn.close()


def reset_all():
    """Wipe every table and recreate them empty -- a full 'start fresh'."""
    conn = get_connection()
    for table in (
        config.RAW_TABLE,
        config.PROCESSED_TABLE,
        config.STATUS_TABLE,
        config.STATUS_DETAILED_TABLE,
        config.WATERMARK_TABLE,
    ):
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.commit()
    _create_tables(conn)
    conn.close()


def query_dicts(sql, params=()):
    """Run a SELECT and return a list of plain dicts (one per row)."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cur = conn.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# ---- watermarks (drive incremental ingestion) ----

def get_watermark(resource_name):
    conn = get_connection()
    cur = conn.execute(
        f"SELECT last_time_generated FROM {config.WATERMARK_TABLE} WHERE resource_name = ?",
        (resource_name,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def set_watermark(resource_name, last_time_generated_iso):
    conn = get_connection()
    conn.execute(
        f"INSERT INTO {config.WATERMARK_TABLE} (resource_name, last_time_generated) VALUES (?, ?) "
        f"ON CONFLICT(resource_name) DO UPDATE SET last_time_generated = excluded.last_time_generated",
        (resource_name, last_time_generated_iso),
    )
    conn.commit()
    conn.close()


# ---- raw ingestion ----

def insert_raw_event(resource_tag, time_generated, detail, row_dict, pulled_at):
    conn = get_connection()
    conn.execute(
        f"INSERT INTO {config.RAW_TABLE} (resource_tag, time_generated, detail, raw_json, pulled_at) "
        f"VALUES (?, ?, ?, ?, ?)",
        (resource_tag, time_generated, detail, json.dumps(row_dict, default=str), pulled_at),
    )
    conn.commit()
    conn.close()


# ---- status (change-only logging) -- ORIGINAL Status tab, do not repurpose ----

def get_latest_status_row(resource_name):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cur = conn.execute(
        f"SELECT * FROM {config.STATUS_TABLE} WHERE resource_name = ? ORDER BY id DESC LIMIT 1",
        (resource_name,),
    )
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def touch_status_row(row_id, checked_at_iso):
    """Status unchanged since last check -- just bump last_checked_at instead of
    inserting a duplicate row, so the history table only grows on real changes."""
    conn = get_connection()
    conn.execute(
        f"UPDATE {config.STATUS_TABLE} SET last_checked_at = ? WHERE id = ?",
        (checked_at_iso, row_id),
    )
    conn.commit()
    conn.close()


def insert_status_row(resource_name, resource_type, last_event_at, last_detail, event_count, status, checked_at_iso):
    conn = get_connection()
    conn.execute(
        f"INSERT INTO {config.STATUS_TABLE} "
        f"(resource_name, resource_type, last_event_at, last_detail, event_count, status, last_checked_at) "
        f"VALUES (?, ?, ?, ?, ?, ?, ?)",
        (resource_name, resource_type, last_event_at, last_detail, event_count, status, checked_at_iso),
    )
    conn.commit()
    conn.close()


# ---- status dev (richer, replace-not-append, essential fields only) ----

def upsert_detailed_status(resource_name, resource_type, snapshot_json, captured_at):
    conn = get_connection()
    conn.execute(
        f"INSERT INTO {config.STATUS_DETAILED_TABLE} (resource_name, resource_type, snapshot_json, captured_at) "
        f"VALUES (?, ?, ?, ?) "
        f"ON CONFLICT(resource_name) DO UPDATE SET "
        f"resource_type = excluded.resource_type, "
        f"snapshot_json = excluded.snapshot_json, "
        f"captured_at = excluded.captured_at",
        (resource_name, resource_type, snapshot_json, captured_at),
    )
    conn.commit()
    conn.close()
