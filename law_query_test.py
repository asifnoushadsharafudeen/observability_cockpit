"""
law_query_test.py

Quick test script for the DIAB PaaS sandbox: query your Log Analytics Workspace (LAW)
using the Azure Monitor Query SDK, authenticating with DefaultAzureCredential.

WHY DefaultAzureCredential (not a hardcoded Managed Identity):
  Locally, on your own machine, there is no Managed Identity available -- that only
  exists for resources running INSIDE Azure (a Function App, VM, etc.). So for local
  testing, DefaultAzureCredential falls back to your own `az login` session instead.
  Later, when this same code runs inside an Azure resource with a Managed Identity
  attached, DefaultAzureCredential automatically picks up the Managed Identity instead --
  zero code changes. This is the same secretless pattern you already used for Databricks
  (Access Connector + Managed Identity) applied here.

SETUP (run once):
    pip install azure-monitor-query azure-identity --break-system-packages
    az login
    az account set --subscription "<your subscription name or ID>"

FIND YOUR WORKSPACE ID (run once, paste the output into WORKSPACE_ID below):
    az monitor log-analytics workspace show \
        --resource-group rg-diab-paas-test-dev \
        --workspace-name law-diab-paas-test \
        --query customerId -o tsv

PERMISSIONS:
    Your account needs "Log Analytics Reader" (or higher) on the LAW.
    If you created the sandbox yourself as subscription owner, you already have this.

RUN:
    python3 law_query_test.py
"""

from datetime import timedelta
from azure.identity import DefaultAzureCredential
from azure.monitor.query import LogsQueryClient, LogsQueryStatus

# --- fill this in from the CLI command above ---
WORKSPACE_ID = "PASTE-YOUR-WORKSPACE-CUSTOMER-ID-HERE"

# --- pick any table you already verified has data in Step 15 of the setup guide ---
QUERY = """
StorageBlobLogs
| take 20
| project TimeGenerated, OperationName, StatusText, CallerIpAddress
"""


def main():
    credential = DefaultAzureCredential()
    client = LogsQueryClient(credential)

    response = client.query_workspace(
        workspace_id=WORKSPACE_ID,
        query=QUERY,
        timespan=timedelta(days=1),
    )

    if response.status == LogsQueryStatus.SUCCESS:
        tables = response.tables
    elif response.status == LogsQueryStatus.PARTIAL:
        print("Partial results -- error info:", response.partial_error)
        tables = response.partial_data
    else:
        print("Query failed.")
        return

    for table in tables:
        print(" | ".join(table.columns))
        for row in table.rows:
            print(" | ".join(str(v) for v in row))


if __name__ == "__main__":
    main()
