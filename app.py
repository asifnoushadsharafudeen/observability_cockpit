"""
app.py - DIAB PaaS Sandbox Cockpit entrypoint.

All the actual logic lives under cockpit/ :
    cockpit/config.py           - workspace ID, tracked resources, essential fields, thresholds
    cockpit/resource_queries.py - builds the KQL for status checks + ingestion
    cockpit/db.py               - all SQLite access
    cockpit/law_client.py       - all Azure Monitor Query SDK access
    cockpit/routers/health.py        -> GET  /health
    cockpit/routers/ingestion.py     -> POST /pull            GET /raw-logs
    cockpit/routers/processing.py    -> POST /process          GET /processed
    cockpit/routers/status.py         -> POST /refresh-status   GET /status            (ORIGINAL -- do not touch)
    cockpit/routers/status_dev.py      -> POST /refresh-status-dev  GET /status-dev    (dev tab, safe to iterate on)
    cockpit/routers/catalog.py          -> GET /catalog
    cockpit/routers/admin.py             -> POST /reset

This file just wires the FastAPI app together. Change tracked resources/queries
in cockpit/config.py, not here.

RUN IT:
    pip install -r requirements.txt --break-system-packages
    uvicorn app:app --reload

Docs UI: http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cockpit.db import init_db
from cockpit.routers import health, ingestion, processing, status, status_dev, catalog, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="DIAB PaaS Sandbox Cockpit", lifespan=lifespan)

# Needed so the React dev server (a different origin/port) can call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(ingestion.router)
app.include_router(processing.router)
app.include_router(status.router)
app.include_router(status_dev.router)
app.include_router(catalog.router)
app.include_router(admin.router)
