"""
resource_queries.py - builds the actual KQL text for a resource, in one place,
so the Data Catalog page, status checks, and ingestion all run the exact same
query logic. The catalog can never show a query that isn't what actually
gets executed, because it calls these same functions.
"""


def _project_clause(resource):
    """Only project the essential fields, if defined -- this is what stops
    'a lot of data' from being pulled for a resource that doesn't need it."""
    fields = resource.get("fields")
    if not fields:
        return None
    return f"project {', '.join(fields)}"


def status_query(resource):
    """Used ONLY by the ORIGINAL Status tab (/refresh-status, /status).
    Do not change this to add new fields -- add to detailed_status_query
    instead, so the original tab can't be broken while iterating."""
    lines = [resource["table"]]
    if resource.get("filter"):
        lines.append(resource["filter"])
    detail_col = resource.get("detail_column")
    detail_expr = f", LastDetail=arg_max(TimeGenerated, {detail_col})" if detail_col else ""
    lines.append(f"summarize LastEvent=max(TimeGenerated), EventCount=count(){detail_expr}")
    return "\n| ".join(lines)


def detailed_status_query(resource):
    """Used by the Status (dev) tab: the single latest row, but restricted to
    the essential 'fields' list from config.py -- one row with every field
    that matters, instead of one arbitrary 'detail' string."""
    lines = [resource["table"]]
    if resource.get("filter"):
        lines.append(resource["filter"])
    project_clause = _project_clause(resource)
    if project_clause:
        lines.append(project_clause)
    lines.append("top 1 by TimeGenerated desc")
    return "\n| ".join(lines)


def incremental_query(resource, since_iso=None, lookback_days=1, take_limit=200):
    """Rows newer than the last watermark (or a bounded lookback on first run),
    restricted to the essential 'fields' list -- this is what makes /pull stop
    hoovering up entire rows, and what makes repeated pulls not re-insert the
    same rows."""
    lines = [resource["table"]]
    if resource.get("filter"):
        lines.append(resource["filter"])
    if since_iso:
        lines.append(f"where TimeGenerated > datetime({since_iso})")
    else:
        lines.append(f"where TimeGenerated > ago({lookback_days}d)")
    project_clause = _project_clause(resource)
    if project_clause:
        lines.append(project_clause)
    lines.append("order by TimeGenerated asc")
    lines.append(f"take {take_limit}")
    return "\n| ".join(lines)
