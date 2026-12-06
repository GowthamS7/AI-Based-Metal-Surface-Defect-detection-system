from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    height: float


class DetectionItem(BaseModel):
    id: int
    detector_source: str = "YOLOv8-Metal"
    yolo_class: str
    yolo_confidence: float
    resnet_class: str
    resnet_confidence: float
    consensus: bool
    final_class: str
    final_confidence: float
    iso_code: str
    color: str
    bbox: BoundingBox
    area_percent: float
    crop_base64: Optional[str] = None


class ResNetClassification(BaseModel):
    predicted_class: str
    confidence: float
    top_k: List[Dict[str, Any]]
    latency_ms: float


class UNetSegmentation(BaseModel):
    defect_pixel_ratio_percent: float
    max_probability: float
    class_coverage_percent: Dict[str, float]
    mask_png_base64: str
    heatmap_png_base64: str
    overlay_png_base64: str
    latency_ms: float


class StageTimings(BaseModel):
    yolo_ms: float
    resnet_ms: float
    unet_ms: float
    llm_ms: float
    total_ms: float


class QCComplianceReport(BaseModel):
    report_id: str
    timestamp_utc: str
    standard: str
    disposition: str  # PASS | CONDITIONAL_REVIEW | REJECT
    severity_grade: str  # GRADE_A_OK | MINOR | MODERATE | CRITICAL
    overall_risk_score: float = Field(..., ge=0.0, le=100.0)
    executive_summary: str
    defect_findings: List[Dict[str, Any]]
    root_cause_analysis: str
    corrective_actions: List[str]
    compliance_checklist: List[Dict[str, Any]]
    llm_provider_used: str
    markdown_report: str


class InspectionResponse(BaseModel):
    inspection_id: str
    filename: str
    inspection_domain: str
    image_width: int
    image_height: int
    original_png_base64: str
    annotated_png_base64: str
    detections: List[DetectionItem]
    global_resnet: ResNetClassification
    unet_segmentation: UNetSegmentation
    timings: StageTimings
    dual_stage_agreement_rate: float
    qc_report: QCComplianceReport
    model_provenance: Dict[str, str]


class QCRegenerateRequest(BaseModel):
    inspection_id: Optional[str] = None
    filename: str = "inspection_sample.jpg"
    inspection_domain: str = "metal_rust"
    standard: str = "ISO 8785 / ISO 8501-1 (Metal & Corrosion)"
    llm_provider: str = "auto"  # auto | gemini | openai | groq | ollama | expert
    api_key: Optional[str] = None
    inspector_notes: Optional[str] = None
    detections: List[DetectionItem] = []
    global_resnet: ResNetClassification
    defect_pixel_ratio_percent: float = 0.0
    class_coverage_percent: Dict[str, float] = {}


class SampleItem(BaseModel):
    id: str
    filename: str
    domain: str = "metal"
    defect_class: str
    display_name: str
    source: str
    width: int
    height: int
    image_url: str
