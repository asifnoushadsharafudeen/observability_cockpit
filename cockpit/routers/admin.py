"""
admin.py - utility endpoints, kept separate from the domain routers on purpose
(status/ingestion/processing/catalog are all "what does the platform look
like"; this file is "housekeeping on the sandbox itself").
"""

from fastapi import APIRouter

from .. import db

router = APIRouter()


@router.post("/reset")
def reset():
    """Wipe all ingested/processed/status data and watermarks -- a full fresh start."""
    db.reset_all()
    return {"status": "reset", "message": "All tables cleared and recreated empty."}
