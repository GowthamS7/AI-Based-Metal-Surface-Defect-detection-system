from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import analytics, inspection, qc_report, samples
from app.services.dataset_service import dataset_service
from app.services.model_hub import model_hub

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("metalguard.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Initializing MetalGuard AI pretrained models and NEU-DET sample cache...")
    provenance = model_hub.load_all()
    logger.info("Models ready: %s", provenance)
    dataset_service.ensure_samples(per_class=2)
    yield


app = FastAPI(
    title="MetalGuard AI — Metal Surface Defect & QC Reporting Microservices",
    version="1.0.0",
    description=(
        "Dual-stage industrial vision pipeline (YOLOv8 + ResNet-50 + UNet) "
        "with automated LLM Quality Control compliance reporting."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(inspection.router)
app.include_router(qc_report.router)
app.include_router(samples.router)
app.include_router(analytics.router)


@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "models_loaded": model_hub.is_loaded,
        "provenance": model_hub.provenance(),
    }


# Serve built React UI if present
_FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")

