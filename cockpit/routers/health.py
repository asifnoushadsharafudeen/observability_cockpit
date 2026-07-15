from datetime import timedelta

from fastapi import APIRouter, HTTPException
from azure.monitor.query import LogsQueryStatus

from .. import config
from ..law_client import get_client

router = APIRouter()


@router.get("/health")
def health():
    client = get_client()
    response = client.query_workspace(
        workspace_id=config.WORKSPACE_ID,
        query="print 'connection ok'",
        timespan=timedelta(minutes=5),
    )
    if response.status == LogsQueryStatus.SUCCESS:
        return {"status": "ok", "message": "Connected to LAW"}
    raise HTTPException(status_code=502, detail="Could not reach LAW")
