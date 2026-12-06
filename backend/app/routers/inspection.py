from __future__ import annotations

import io
import uuid
from typing import Optional

import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image

from app.schemas import InspectionResponse, StageTimings
from app.services.dataset_service import dataset_service
from app.services.llm_qc_service import llm_qc_service
from app.services.model_hub import model_hub
from app.services.storage_service import storage_service
from app.services.vision_pipeline import vision_pipeline

router = APIRouter(prefix="/api/v1", tags=["Vision Microservices"])


async def _load_pil_from_request(
    file: Optional[UploadFile], sample_filename: Optional[str]
) -> tuple[Image.Image, str]:
    if file is not None:
        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        try:
            img = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid image file: {exc}") from exc
        return img, (file.filename or "uploaded_surface.png")

    if sample_filename:
        path = dataset_service.get_sample_path(sample_filename)
        if not path:
            raise HTTPException(status_code=404, detail=f"Sample '{sample_filename}' not found.")
        return Image.open(path).convert("RGB"), path.name

    raise HTTPException(
        status_code=400,
        detail="Provide either an uploaded image file or a sample_filename.",
    )


@router.post("/inspect", response_model=InspectionResponse)
async def run_full_inspection(
    file: Optional[UploadFile] = File(default=None),
    sample_filename: Optional[str] = Form(default=None),
    inspection_domain: str = Form(default="metal_rust"),
    conf_threshold: float = Form(default=0.25),
    iou_threshold: float = Form(default=0.45),
    seg_threshold: float = Form(default=0.35),
    enable_resnet: bool = Form(default=True),
    enable_unet: bool = Form(default=True),
    standard: str = Form(default="auto"),
    llm_provider: str = Form(default="auto"),
    api_key: Optional[str] = Form(default=None),
    inspector_notes: Optional[str] = Form(default=None),
) -> InspectionResponse:
    pil_img, filename = await _load_pil_from_request(file, sample_filename)

    vision_out = vision_pipeline.inspect(
        pil_img=pil_img,
        conf_threshold=conf_threshold,
        iou_threshold=iou_threshold,
        seg_threshold=seg_threshold,
        enable_resnet=enable_resnet,
        enable_unet=enable_unet,
        inspection_domain=inspection_domain,
    )

    qc_report, llm_ms = llm_qc_service.generate(
        filename=filename,
        detections=vision_out["detections"],
        global_resnet=vision_out["global_resnet"],
        defect_pixel_ratio=vision_out["unet_segmentation"].defect_pixel_ratio_percent,
        class_coverage=vision_out["unet_segmentation"].class_coverage_percent,
        inspection_domain=inspection_domain,
        standard=standard,
        llm_provider=llm_provider,
        api_key=api_key,
        inspector_notes=inspector_notes,
    )

    t: StageTimings = vision_out["timings"]
    timings = StageTimings(
        yolo_ms=t.yolo_ms,
        resnet_ms=t.resnet_ms,
        unet_ms=t.unet_ms,
        llm_ms=llm_ms,
        total_ms=round(t.total_ms + llm_ms, 2),
    )

    inspection_id = f"INSP-{uuid.uuid4().hex[:10].upper()}"
    defect_classes = [
        d.final_class for d in vision_out["detections"] if d.final_class != "normal"
    ]
    primary_defect = (
        defect_classes[0]
        if defect_classes
        else (
            vision_out["global_resnet"].predicted_class
            if inspection_domain in ("metal", "metal_rust")
            else "normal"
        )
    )

    storage_service.save_inspection(
        inspection_id=inspection_id,
        created_at=qc_report.timestamp_utc,
        filename=filename,
        disposition=qc_report.disposition,
        severity_grade=qc_report.severity_grade,
        risk_score=qc_report.overall_risk_score,
        defect_classes=defect_classes,
        primary_defect=primary_defect,
        unet_pixel_ratio=vision_out["unet_segmentation"].defect_pixel_ratio_percent,
        agreement_rate=vision_out["dual_stage_agreement_rate"],
        total_ms=timings.total_ms,
        qc_report_dict=qc_report.model_dump(),
    )

    return InspectionResponse(
        inspection_id=inspection_id,
        filename=filename,
        inspection_domain=inspection_domain,
        image_width=vision_out["width"],
        image_height=vision_out["height"],
        original_png_base64=vision_out["original_png_base64"],
        annotated_png_base64=vision_out["annotated_png_base64"],
        detections=vision_out["detections"],
        global_resnet=vision_out["global_resnet"],
        unet_segmentation=vision_out["unet_segmentation"],
        timings=timings,
        dual_stage_agreement_rate=vision_out["dual_stage_agreement_rate"],
        qc_report=qc_report,
        model_provenance=vision_out["model_provenance"],
    )


@router.post("/detect")
async def detect_only(
    file: Optional[UploadFile] = File(default=None),
    sample_filename: Optional[str] = Form(default=None),
    inspection_domain: str = Form(default="metal_rust"),
    conf_threshold: float = Form(default=0.25),
    iou_threshold: float = Form(default=0.45),
):
    model_hub.load_all()
    pil_img, filename = await _load_pil_from_request(file, sample_filename)
    boxes, _, latency_ms = vision_pipeline.run_yolo(
        np.array(pil_img),
        conf_threshold=conf_threshold,
        iou_threshold=iou_threshold,
        inspection_domain=inspection_domain,
    )
    return {
        "service": "multi-domain-yolo-detection",
        "inspection_domain": inspection_domain,
        "filename": filename,
        "latency_ms": round(latency_ms, 2),
        "detections": boxes,
    }


@router.post("/classify")
async def classify_only(
    file: Optional[UploadFile] = File(default=None),
    sample_filename: Optional[str] = Form(default=None),
):
    model_hub.load_all()
    pil_img, filename = await _load_pil_from_request(file, sample_filename)
    pred_cls, conf, top_k = vision_pipeline.run_resnet_on_pil(pil_img)
    return {
        "service": "resnet50-classification",
        "filename": filename,
        "predicted_class": pred_cls,
        "confidence": round(conf, 4),
        "top_k": top_k,
    }


@router.post("/segment")
async def segment_only(
    file: Optional[UploadFile] = File(default=None),
    sample_filename: Optional[str] = Form(default=None),
    inspection_domain: str = Form(default="metal_rust"),
    seg_threshold: float = Form(default=0.35),
):
    model_hub.load_all()
    pil_img, filename = await _load_pil_from_request(file, sample_filename)
    rgb = np.array(pil_img)
    boxes, extra_masks, _ = vision_pipeline.run_yolo(
        rgb, conf_threshold=0.25, iou_threshold=0.45, inspection_domain=inspection_domain
    )
    seg, _ = vision_pipeline.run_unet(
        rgb,
        seg_threshold=seg_threshold,
        roi_boxes=boxes,
        extra_masks=extra_masks,
        inspection_domain=inspection_domain,
    )
    return {
        "service": "multi-domain-segmentation",
        "inspection_domain": inspection_domain,
        "filename": filename,
        "segmentation": seg,
    }
