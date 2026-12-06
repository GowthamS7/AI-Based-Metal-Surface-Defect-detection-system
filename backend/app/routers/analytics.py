from __future__ import annotations

from fastapi import APIRouter, Query

from app.services.storage_service import storage_service

router = APIRouter(prefix="/api/v1", tags=["QC Analytics & History"])


@router.get("/history")
def get_history(limit: int = Query(default=40, ge=1, le=200)):
    return {"items": storage_service.list_history(limit=limit)}


@router.get("/analytics")
def get_analytics():
    return storage_service.analytics_summary()

