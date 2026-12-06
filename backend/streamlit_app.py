"""Optional interactive Streamlit testing dashboard backed by the FastAPI microservices."""

import base64
import io
import os
import requests
import streamlit as st
from PIL import Image

API_URL = os.getenv("METALGUARD_API_URL", "http://127.0.0.1:8000/api/v1")

st.set_page_config(
    page_title="MetalGuard AI — Streamlit Testing Console",
    page_icon="🛡️",
    layout="wide",
)

st.title("MetalGuard AI — Dual-Stage Metal Defect & QC Testing Dashboard")
st.caption("YOLOv8 Detection + ResNet-50 Verification + UNet Segmentation + LLM QC Compliance")

with st.sidebar:
    st.header("Pipeline Controls")
    domain = st.selectbox(
        "Inspection Domain",
        ["metal_rust", "metal", "rust", "pcb", "crack", "all"],
        format_func=lambda x: {
            "metal_rust": "Metal Defects + Rust",
            "metal": "Metal Surface Only (NEU-DET)",
            "rust": "Rust & Corrosion",
            "pcb": "PCB Board Defects",
            "crack": "Surface Cracks",
            "all": "All Domains (Multi-Surface)",
        }[x],
    )
    conf = st.slider("Detection Confidence", 0.05, 0.90, 0.25, 0.05)
    iou = st.slider("NMS IoU Threshold", 0.10, 0.90, 0.45, 0.05)
    seg_thr = st.slider("Segmentation Threshold", 0.10, 0.90, 0.35, 0.05)
    standard = st.selectbox("QC Standard", ["auto", "ISO 8785 / ASTM A480", "ISO 8501-1 / ASTM D610", "IPC-A-610 / IPC-600", "ACI 224R / ASTM E165"])
    provider = st.selectbox("LLM Provider", ["auto", "expert", "gemini", "openai", "groq", "ollama"])
    api_key = st.text_input("Optional API Key", type="password")

col_in, col_res = st.columns([1, 2])
with col_in:
    uploaded = st.file_uploader("Upload metal surface image", type=["jpg", "jpeg", "png", "bmp"])
    samples = []
    try:
        samples = requests.get(f"{API_URL}/samples", timeout=5).json()
    except Exception:
        st.warning("FastAPI backend not reachable on " + API_URL)

    chosen_sample = None
    if samples:
        sample_map = {f"{s['display_name']} ({s['filename']})": s["filename"] for s in samples}
        sel = st.selectbox("Or select NEU-DET dataset sample", ["-- None --"] + list(sample_map.keys()))
        if sel != "-- None --":
            chosen_sample = sample_map[sel]

    run_btn = st.button("Run Dual-Stage Inspection", type="primary", use_container_width=True)

if run_btn and (uploaded or chosen_sample):
    data = {
        "inspection_domain": domain,
        "conf_threshold": conf,
        "iou_threshold": iou,
        "seg_threshold": seg_thr,
        "standard": standard,
        "llm_provider": provider,
    }
    if api_key:
        data["api_key"] = api_key

    files = None
    if uploaded:
        files = {"file": (uploaded.name, uploaded.getvalue(), uploaded.type or "image/jpeg")}
    else:
        data["sample_filename"] = chosen_sample

    with st.spinner("Running YOLOv8 -> ResNet-50 -> UNet -> QC Report..."):
        resp = requests.post(f"{API_URL}/inspect", data=data, files=files, timeout=60)
        resp.raise_for_status()
        res = resp.json()

    with col_res:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Disposition", res["qc_report"]["disposition"])
        m2.metric("Risk Score", f"{res['qc_report']['overall_risk_score']}/100")
        m3.metric("UNet Defect Area", f"{res['unet_segmentation']['defect_pixel_ratio_percent']}%")
        m4.metric("Total Latency", f"{res['timings']['total_ms']} ms")

        t1, t2, t3 = st.tabs(["YOLOv8 + ResNet Overlay", "UNet Segmentation", "UNet Heatmap"])
        for tab, key in [
            (t1, res["annotated_png_base64"]),
            (t2, res["unet_segmentation"]["overlay_png_base64"]),
            (t3, res["unet_segmentation"]["heatmap_png_base64"]),
        ]:
            with tab:
                img = Image.open(io.BytesIO(base64.b64decode(key)))
                st.image(img, use_container_width=True)

        st.markdown(res["qc_report"]["markdown_report"])

