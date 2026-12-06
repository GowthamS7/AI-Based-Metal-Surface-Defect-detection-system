from __future__ import annotations

from typing import List

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.schemas import SampleItem
from app.services.dataset_service import dataset_service

router = APIRouter(prefix="/api/v1", tags=["NEU-DET Dataset Samples"])


@router.get("/samples", response_model=List[SampleItem])
def list_samples():
    return dataset_service.ensure_samples(per_class=2)


@router.get("/samples/{filename}")
def get_sample_image(filename: str):
    path = dataset_service.get_sample_path(filename)
    if not path:
        raise HTTPException(status_code=404, detail="Sample image not found.")
    return FileResponse(path)

