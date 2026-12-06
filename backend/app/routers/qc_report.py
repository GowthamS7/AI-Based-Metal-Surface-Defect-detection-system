from __future__ import annotations

from fastapi import APIRouter

from app.schemas import QCComplianceReport, QCRegenerateRequest
from app.services.llm_qc_service import llm_qc_service

router = APIRouter(prefix="/api/v1", tags=["LLM QC Reporting"])


@router.post("/qc-report", response_model=QCComplianceReport)
def generate_qc_report(req: QCRegenerateRequest) -> QCComplianceReport:
    report, _ = llm_qc_service.generate(
        filename=req.filename,
        detections=req.detections,
        global_resnet=req.global_resnet,
        defect_pixel_ratio=req.defect_pixel_ratio_percent,
        class_coverage=req.class_coverage_percent,
        inspection_domain=req.inspection_domain,
        standard=req.standard,
        llm_provider=req.llm_provider,
        api_key=req.api_key,
        inspector_notes=req.inspector_notes,
    )
    return report
