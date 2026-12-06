from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.config import DEFECT_METADATA, DOMAIN_DEFAULT_STANDARDS, settings
from app.schemas import DetectionItem, QCComplianceReport, ResNetClassification


def _compute_risk_and_disposition(
    detections: List[DetectionItem],
    global_resnet: ResNetClassification,
    defect_pixel_ratio: float,
    inspection_domain: str = "metal_rust",
) -> tuple[float, str, str]:
    defect_boxes = [d for d in detections if d.final_class != "normal"]
    if not defect_boxes and defect_pixel_ratio < 0.8:
        return 5.0, "PASS", "GRADE_A_OK"

    weighted_sum = 0.0
    for d in defect_boxes:
        meta = DEFECT_METADATA.get(
            d.final_class, {"severity_weight": 0.72}
        )
        weighted_sum += meta["severity_weight"] * d.final_confidence * (1.0 + d.area_percent / 18.0)

    raw_score = min(
        99.0,
        weighted_sum * 28.0 + defect_pixel_ratio * 2.4 + (14.0 if len(defect_boxes) >= 3 else 0.0),
    )
    if not defect_boxes and defect_pixel_ratio >= 0.8:
        if inspection_domain in ("metal", "metal_rust"):
            meta = DEFECT_METADATA.get(global_resnet.predicted_class, DEFECT_METADATA["scratches"])
            raw_score = min(85.0, 22.0 + defect_pixel_ratio * 3.2 + meta["severity_weight"] * 18.0)
        else:
            raw_score = min(85.0, 20.0 + defect_pixel_ratio * 3.0)

    risk_score = round(float(raw_score), 1)
    if risk_score >= 65.0:
        return risk_score, "REJECT", "CRITICAL"
    if risk_score >= 35.0:
        return risk_score, "CONDITIONAL_REVIEW", "MODERATE"
    if risk_score >= 15.0:
        return risk_score, "CONDITIONAL_REVIEW", "MINOR"
    return risk_score, "PASS", "GRADE_A_OK"


def _build_expert_report(
    report_id: str,
    timestamp_utc: str,
    filename: str,
    standard: str,
    inspection_domain: str,
    detections: List[DetectionItem],
    global_resnet: ResNetClassification,
    defect_pixel_ratio: float,
    class_coverage: Dict[str, float],
    inspector_notes: Optional[str],
    provider_label: str,
) -> QCComplianceReport:
    risk_score, disposition, severity_grade = _compute_risk_and_disposition(
        detections, global_resnet, defect_pixel_ratio, inspection_domain
    )
    defect_boxes = [d for d in detections if d.final_class != "normal"]

    counts: Dict[str, int] = {}
    for d in defect_boxes:
        counts[d.final_class] = counts.get(d.final_class, 0) + 1

    findings: List[Dict[str, Any]] = []
    causes: List[str] = []
    actions: List[str] = []

    if counts:
        for cls_name, cnt in sorted(counts.items(), key=lambda x: x[1], reverse=True):
            meta = DEFECT_METADATA.get(
                cls_name,
                {
                    "display": cls_name.replace("_", " ").title(),
                    "iso_code": f"QC-{cls_name[:4].upper()}",
                    "severity_weight": 0.72,
                    "cause": f"Detected {cls_name.replace('_', ' ')} anomaly during automated vision scan.",
                    "action": "Perform secondary manual inspection and isolate affected unit.",
                },
            )
            cls_boxes = [d for d in defect_boxes if d.final_class == cls_name]
            max_conf = max(d.final_confidence for d in cls_boxes)
            total_box_area = round(sum(d.area_percent for d in cls_boxes), 2)
            findings.append(
                {
                    "defect_type": meta["display"],
                    "iso_code": meta["iso_code"],
                    "count": cnt,
                    "peak_confidence": round(max_conf * 100, 1),
                    "bbox_area_percent": total_box_area,
                    "severity": "HIGH" if meta["severity_weight"] >= 0.8 else "MEDIUM",
                }
            )
            causes.append(f"{meta['display']} ({meta['iso_code']}): {meta['cause']}")
            actions.append(meta["action"])
    elif defect_pixel_ratio >= 0.8:
        cls_name = global_resnet.predicted_class if inspection_domain in ("metal", "metal_rust") else "patches"
        meta = DEFECT_METADATA.get(cls_name, DEFECT_METADATA["scratches"])
        findings.append(
            {
                "defect_type": meta["display"],
                "iso_code": meta["iso_code"],
                "count": 1,
                "peak_confidence": round(global_resnet.confidence * 100, 1),
                "bbox_area_percent": round(defect_pixel_ratio, 2),
                "severity": "MEDIUM",
            }
        )
        causes.append(f"Pixel segmentation anomaly flag ({meta['display']}): {meta['cause']}")
        actions.append(meta["action"])
    else:
        findings.append(
            {
                "defect_type": "No Actionable Defects Detected",
                "iso_code": "QC-PASS-OK",
                "count": 0,
                "peak_confidence": 98.0,
                "bbox_area_percent": 0.0,
                "severity": "NONE",
            }
        )
        causes.append("Inspected surface exhibits nominal uniformity with zero critical defects.")
        actions.append("Release batch/unit to downstream assembly or shipping.")

    domain_label = {
        "metal_rust": "Metal & Corrosion",
        "metal": "Metal Strip",
        "rust": "Rust & Corrosion",
        "pcb": "PCB Board",
        "crack": "Crack & Structural",
        "all": "Multi-Domain",
    }.get(inspection_domain, "Industrial Surface")

    if disposition == "REJECT":
        summary = (
            f"Specimen '{filename}' ({domain_label}) FAILED {standard} compliance with a composite "
            f"risk index of {risk_score}/100 ({severity_grade}). Vision models localized "
            f"{len(defect_boxes)} defect region(s) with {defect_pixel_ratio:.2f}% segmented area coverage. "
            f"Immediate quarantine and corrective disposition required."
        )
    elif disposition == "CONDITIONAL_REVIEW":
        summary = (
            f"Specimen '{filename}' ({domain_label}) flagged for CONDITIONAL QC REVIEW under {standard} "
            f"(Risk Score: {risk_score}/100, {severity_grade}). Pipeline identified {len(defect_boxes)} "
            f"region(s) and {defect_pixel_ratio:.2f}% segmented coverage; engineering verification recommended."
        )
    else:
        summary = (
            f"Specimen '{filename}' ({domain_label}) PASSED {standard} quality inspection "
            f"(Risk Score: {risk_score}/100). Segmented anomaly area ({defect_pixel_ratio:.2f}%) and "
            f"defect checks remain within acceptable tolerance thresholds."
        )

    if inspector_notes:
        summary += f" Operator note: {inspector_notes.strip()}"

    critical_classes = {
        "inclusion",
        "pitted_surface",
        "severe-corrosion",
        "corrosion",
        "rust",
        "open_circuit",
        "short",
        "short_circuit",
        "missing_hole",
        "pcb_damage",
        "crack",
    }
    has_critical = any(
        d.final_class in critical_classes and d.final_confidence >= 0.70
        for d in defect_boxes
    )

    checklist = [
        {
            "criterion": "Localized Defect Count <= 2",
            "measured": f"{len(defect_boxes)} defect(s)",
            "passed": len(defect_boxes) <= 2,
        },
        {
            "criterion": "Segmented Defect Area <= 3.5%",
            "measured": f"{defect_pixel_ratio:.2f}%",
            "passed": defect_pixel_ratio <= 3.5,
        },
        {
            "criterion": "Zero Critical Faults (Rust/Short/Open/Crack/Pit >= 70%)",
            "measured": "Violated" if has_critical else "Compliant",
            "passed": not has_critical,
        },
        {
            "criterion": f"Compliance Baseline ({standard})",
            "measured": disposition,
            "passed": disposition == "PASS",
        },
    ]

    md_lines = [
        f"# Quality Control Compliance Report — `{report_id}`",
        f"- **Specimen:** `{filename}`",
        f"- **Inspection Domain:** `{domain_label}`",
        f"- **Inspection Standard:** `{standard}`",
        f"- **Timestamp (UTC):** `{timestamp_utc}`",
        f"- **Final Disposition:** **{disposition}** (`{severity_grade}`, Risk Score: **{risk_score}/100**)",
        f"- **Segmented Defect Area:** `{defect_pixel_ratio:.2f}%`",
        "",
        "## Executive Summary",
        summary,
        "",
        "## Defect Findings",
    ]
    for f_item in findings:
        md_lines.append(
            f"- **{f_item['defect_type']}** (`{f_item['iso_code']}`): "
            f"{f_item['count']} region(s), peak conf {f_item['peak_confidence']}%, "
            f"bbox area {f_item['bbox_area_percent']}% [{f_item['severity']}]"
        )
    md_lines.extend(
        [
            "",
            "## Root Cause Analysis",
            " ".join(causes),
            "",
            "## Recommended Corrective Actions",
            *[f"1. {act}" for act in dict.fromkeys(actions)],
        ]
    )

    return QCComplianceReport(
        report_id=report_id,
        timestamp_utc=timestamp_utc,
        standard=standard,
        disposition=disposition,
        severity_grade=severity_grade,
        overall_risk_score=risk_score,
        executive_summary=summary,
        defect_findings=findings,
        root_cause_analysis=" ".join(causes),
        corrective_actions=list(dict.fromkeys(actions)),
        compliance_checklist=checklist,
        llm_provider_used=provider_label,
        markdown_report="\n".join(md_lines),
    )


def _build_llm_prompt(
    filename: str,
    standard: str,
    inspection_domain: str,
    detections: List[DetectionItem],
    global_resnet: ResNetClassification,
    defect_pixel_ratio: float,
    class_coverage: Dict[str, float],
    inspector_notes: Optional[str],
    baseline: QCComplianceReport,
) -> str:
    payload = {
        "filename": filename,
        "inspection_domain": inspection_domain,
        "standard": standard,
        "baseline_disposition": baseline.disposition,
        "baseline_risk_score": baseline.overall_risk_score,
        "detections": [
            {
                "id": d.id,
                "detector": d.detector_source,
                "final_class": d.final_class,
                "final_conf": d.final_confidence,
                "area_percent": d.area_percent,
            }
            for d in detections
        ],
        "segmented_defect_pixel_ratio_percent": defect_pixel_ratio,
        "class_coverage_percent": class_coverage,
        "inspector_notes": inspector_notes or "",
    }
    return (
        "You are a senior industrial Quality Control (QC) compliance engineer covering metallurgy, "
        "corrosion engineering, IPC PCB manufacturing, and structural NDT. "
        "Given the multi-stage vision telemetry JSON below, return ONLY valid JSON with keys: "
        '"executive_summary" (string, 2-3 concise technical sentences), '
        '"root_cause_analysis" (string, process/material failure cause), '
        '"corrective_actions" (array of 2-4 specific shop-floor corrective action strings).\n\n'
        f"Telemetry:\n{json.dumps(payload, indent=2)}"
    )


class LLMQCService:
    """Generates structured QC compliance reports via Gemini/OpenAI/Groq/Ollama or Expert Fallback."""

    def generate(
        self,
        filename: str,
        detections: List[DetectionItem],
        global_resnet: ResNetClassification,
        defect_pixel_ratio: float,
        class_coverage: Dict[str, float],
        inspection_domain: str = "metal_rust",
        standard: str = "auto",
        llm_provider: str = "auto",
        api_key: Optional[str] = None,
        inspector_notes: Optional[str] = None,
    ) -> tuple[QCComplianceReport, float]:
        t0 = time.perf_counter()
        report_id = f"QC-{uuid.uuid4().hex[:8].upper()}"
        timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        resolved_std = (
            DOMAIN_DEFAULT_STANDARDS.get(inspection_domain, DOMAIN_DEFAULT_STANDARDS["metal_rust"])
            if not standard or standard.lower() == "auto"
            else standard
        )

        baseline = _build_expert_report(
            report_id=report_id,
            timestamp_utc=timestamp_utc,
            filename=filename,
            standard=resolved_std,
            inspection_domain=inspection_domain,
            detections=detections,
            global_resnet=global_resnet,
            defect_pixel_ratio=defect_pixel_ratio,
            class_coverage=class_coverage,
            inspector_notes=inspector_notes,
            provider_label="Industrial QC Expert Engine (Deterministic)",
        )

        chosen = llm_provider.lower().strip()
        if chosen == "expert":
            return baseline, round((time.perf_counter() - t0) * 1000.0, 2)

        prompt = _build_llm_prompt(
            filename,
            resolved_std,
            inspection_domain,
            detections,
            global_resnet,
            defect_pixel_ratio,
            class_coverage,
            inspector_notes,
            baseline,
        )

        llm_json: Optional[Dict[str, Any]] = None
        used_provider: Optional[str] = None

        gemini_key = api_key if chosen == "gemini" and api_key else settings.gemini_api_key
        openai_key = api_key if chosen == "openai" and api_key else settings.openai_api_key
        groq_key = api_key if chosen == "groq" and api_key else settings.groq_api_key

        if chosen in ("auto", "gemini") and gemini_key:
            llm_json = self._call_gemini(prompt, gemini_key)
            if llm_json:
                used_provider = "Google Gemini (gemini-2.0-flash)"

        if not llm_json and chosen in ("auto", "openai") and openai_key:
            llm_json = self._call_openai_compatible(
                "https://api.openai.com/v1/chat/completions",
                openai_key,
                "gpt-4o-mini",
                prompt,
            )
            if llm_json:
                used_provider = "OpenAI (gpt-4o-mini)"

        if not llm_json and chosen in ("auto", "groq") and groq_key:
            llm_json = self._call_openai_compatible(
                "https://api.groq.com/openai/v1/chat/completions",
                groq_key,
                "llama-3.3-70b-versatile",
                prompt,
            )
            if llm_json:
                used_provider = "Groq (llama-3.3-70b-versatile)"

        if not llm_json and chosen == "ollama":
            llm_json = self._call_ollama(prompt)
            if llm_json:
                used_provider = "Ollama Local LLM"

        if llm_json and used_provider:
            baseline.executive_summary = str(
                llm_json.get("executive_summary", baseline.executive_summary)
            )
            baseline.root_cause_analysis = str(
                llm_json.get("root_cause_analysis", baseline.root_cause_analysis)
            )
            acts = llm_json.get("corrective_actions")
            if isinstance(acts, list) and acts:
                baseline.corrective_actions = [str(a) for a in acts[:5]]
            baseline.llm_provider_used = used_provider
            baseline.markdown_report = self._rebuild_markdown(baseline, filename)

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return baseline, elapsed_ms

    def _rebuild_markdown(self, r: QCComplianceReport, filename: str) -> str:
        lines = [
            f"# Quality Control Compliance Report — `{r.report_id}`",
            f"- **Specimen:** `{filename}`",
            f"- **Inspection Standard:** `{r.standard}`",
            f"- **Timestamp (UTC):** `{r.timestamp_utc}`",
            f"- **Final Disposition:** **{r.disposition}** (`{r.severity_grade}`, Risk Score: **{r.overall_risk_score}/100**)",
            f"- **Generated By:** `{r.llm_provider_used}`",
            "",
            "## Executive Summary",
            r.executive_summary,
            "",
            "## Root Cause Analysis",
            r.root_cause_analysis,
            "",
            "## Recommended Corrective Actions",
            *[f"1. {a}" for a in r.corrective_actions],
        ]
        return "\n".join(lines)

    def _parse_json_text(self, text: str) -> Optional[Dict[str, Any]]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
        try:
            data = json.loads(cleaned)
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    def _call_gemini(self, prompt: str, api_key: str) -> Optional[Dict[str, Any]]:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={api_key}"
        )
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, json=body)
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return self._parse_json_text(text)
        except Exception:
            return None

    def _call_openai_compatible(
        self, url: str, api_key: str, model: str, prompt: str
    ) -> Optional[Dict[str, Any]]:
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, headers=headers, json=body)
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                return self._parse_json_text(text)
        except Exception:
            return None

    def _call_ollama(self, prompt: str) -> Optional[Dict[str, Any]]:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
        body = {"model": "llama3.2", "prompt": prompt, "format": "json", "stream": False}
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, json=body)
                resp.raise_for_status()
                return self._parse_json_text(resp.json().get("response", ""))
        except Exception:
            return None


llm_qc_service = LLMQCService()
