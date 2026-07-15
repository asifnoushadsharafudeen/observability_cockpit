"""
config.py - all the sandbox-specific settings in one place.

RESOURCES is the single source of truth for: what the Data Catalog page shows,
what /refresh-status and /refresh-status-dev check, and what /pull ingests.
Add a new resource by adding one entry here -- nothing else needs to change.

Each resource entry:
    name          - display name
    type          - short category label (used for color-coding tags in the UI)
    table         - the LAW table this resource's diagnostic logs land in
    description   - human-readable explanation of what this pulls and why
    detail_column - single column used by the ORIGINAL Status tab (untouched --
                    do not repurpose this for the dev tab)
    fields        - the essential columns to actually pull, used by ingestion
                    (/pull) and the Status (dev) tab. Keep this list deliberate --
                    the whole point is NOT pulling entire rows. Verify each
                    field actually exists in your workspace via the Ingested
                    Data / Data Catalog pages before trusting it.
    filter        - optional extra KQL "where" clause, e.g. to scope a shared
                    table like AzureDiagnostics down to one resource type
"""

WORKSPACE_ID = "691ce0a0-6de8-43be-96e0-6522b0f96076"
DB_PATH = "cockpit.db"

RAW_TABLE = "law_events"
PROCESSED_TABLE = "processed_kpis"
STATUS_TABLE = "resource_status"
STATUS_DETAILED_TABLE = "resource_status_detailed"
WATERMARK_TABLE = "ingestion_watermarks"

# How old a "last event" can be before we call a resource "stale" instead of
# "reporting". This is a manual/periodic-pull sandbox, not continuous
# streaming, so don't set this too tight -- 2 hours is a reasonable start.
FRESHNESS_THRESHOLD_MINUTES = 120

# First-ever pull for a resource has no watermark yet -- how far back to look.
DEFAULT_LOOKBACK_DAYS = 1

RESOURCES = [
    {
        "name": "Storage Blob",
        "type": "Storage",
        "table": "StorageBlobLogs",
        "description": "Blob read/write/delete activity on the sandbox storage account.",
        "detail_column": "OperationName",
        "fields": [
            "TimeGenerated",
            "OperationName",
            "StatusText",
            "StatusCode",
            "CallerIpAddress",       # note lowercase "p" -- differs from Key Vault's CallerIPAddress
            "AuthenticationType",    # should always show identity-based auth, never key-based -- worth watching
            "RequesterObjectId",     # who
            "Uri",                   # which blob/container
            "CorrelationId",
        ],
    },
    {
        "name": "Key Vault",
        "type": "KeyVault",
        "table": "AzureDiagnostics",
        "description": "Secret/key/certificate access and management operations.",
        "detail_column": "OperationName",
        "filter": 'where ResourceProvider =~ "MICROSOFT.KEYVAULT"',
        "fields": [
            "TimeGenerated",
            "OperationName",
            "ResultType",
            "ResultSignature",
            "ResultDescription",     # added: more context on failures than ResultSignature alone
            "CallerIPAddress",       # note uppercase "IP" -- differs from Storage's CallerIpAddress
            "Resource",
            "CorrelationId",
            "requestUri_s",          # added: identifies which secret/key/cert was touched -- verify this exists in your schema
        ],
    },
    {
        "name": "Databricks Cluster",
        "type": "Databricks",
        "table": "DatabricksClusters",
        "description": "Cluster lifecycle events (create/start/resize/terminate).",
        "detail_column": "ActionName",
        # NOTE: lower confidence than Key Vault/Storage -- Databricks resource-specific
        # log schemas vary more. Verify these against real ingested data before relying
        # on them; adjust here if any field comes back empty/missing.
        "fields": [
            "TimeGenerated",
            "ActionName",
            "RequestId",
            "SourceIPAddress",
            "UserIdentity",
            "Response",
        ],
    },
]
