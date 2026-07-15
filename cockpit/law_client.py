"""
law_client.py - everything that talks to the Log Analytics Workspace lives here.
Routers should never import azure.monitor.query directly -- go through these
helpers so the auth/parsing logic only exists in one place.
"""

from datetime import datetime, timezone

from azure.identity import DefaultAzureCredential
from azure.monitor.query import LogsQueryClient, LogsQueryStatus


def get_client():
    # DefaultAzureCredential: locally this uses your `az login` session; once this
    # runs inside Azure (Container App/VM with a Managed Identity attached), it
    # picks up the Managed Identity automatically instead -- no code change needed.
    return LogsQueryClient(DefaultAzureCredential())


def iter_tables(response):
    """Yield the LogsTable objects from a query response, whether it fully or
    partially succeeded. Returns [] on failure."""
    if response.status == LogsQueryStatus.SUCCESS:
        return response.tables
    if response.status == LogsQueryStatus.PARTIAL:
        return response.partial_data
    return []


def row_as_dict(table, row):
    """Zip a LogsTable's column names with one of its rows, so callers can read
    columns by name (e.g. row_dict['TimeGenerated']) instead of guessing position."""
    return dict(zip(table.columns, list(row)))


def parse_timestamp(value):
    """The SDK sometimes returns a datetime column as a datetime object, sometimes
    as a string. Normalize to a timezone-aware datetime, or None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None
