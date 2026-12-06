from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CACHE_DIR = BASE_DIR / "cache"
WEIGHTS_DIR = CACHE_DIR / "weights"
SAMPLES_DIR = CACHE_DIR / "samples"
DB_PATH = CACHE_DIR / "qc_inspections.db"

for _d in (CACHE_DIR, WEIGHTS_DIR, SAMPLES_DIR):
    _d.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Metal surface defect models (NEU-DET / Severstal)
    yolo_hf_repo: str = "Aarun-1/defect-detector-neu-det"
    yolo_fallback_repo: str = "Madhurhit/qualiedge-steel-defect-yolov8n"
    resnet_hf_repo: str = "mdsajjadullah/steel-surface-defect-detection-resnet50"
    unet_hf_repo: str = "pavan-yadav-sde/surface-defect-segmentation"
    neu_det_dataset_repo: str = "KeenForgeAI/NEU-DET-corrected"

    # Multi-domain specialist models (Rust, PCB, Crack)
    rust_hf_repo: str = "Decizez/yolov-corrosion-detection"
    pcb_bare_hf_repo: str = "Tanishjain9/pcb-defect-detection-yolov8"
    pcb_seg_hf_repo: str = "keremberke/yolov8m-pcb-defect-segmentation"
    crack_hf_repo: str = "OpenSistemas/YOLOv8-crack-seg"

    gemini_api_key: str = ""
    openai_api_key: str = ""
    groq_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000


settings = Settings()

NEU_DET_CLASSES = [
    "crazing",
    "inclusion",
    "patches",
    "pitted_surface",
    "rolled-in_scale",
    "scratches",
]

UNET_CLASSES = [
    "pitting",
    "inclusion",
    "scratch",
    "patch",
]

DOMAIN_DEFAULT_STANDARDS = {
    "metal_rust": "ISO 8785 / ISO 8501-1 (Metal & Corrosion)",
    "metal": "ISO 8785 / ASTM A480 (Steel Strip)",
    "rust": "ISO 8501-1 / ASTM D610 (Corrosion Grade)",
    "pcb": "IPC-A-610 / IPC-600 Class 2 (PCB Inspection)",
    "crack": "ACI 224R / ASTM E165 (Crack Compliance)",
    "all": "Multi-Domain Industrial QC Baseline",
}

DEFECT_METADATA = {
    # --- Metal Surface (NEU-DET) ---
    "crazing": {
        "display": "Crazing (Micro-Cracks)",
        "domain": "metal",
        "severity_weight": 0.72,
        "iso_code": "ISO-8785-CRZ",
        "color": "#f97316",
        "cause": "Thermal stress gradients and rapid cooling on hot-rolled steel strip surfaces.",
        "action": "Inspect run-out table cooling uniformity; route coil for skin-pass grinding if depth > 0.15 mm.",
    },
    "inclusion": {
        "display": "Inclusion",
        "domain": "metal",
        "severity_weight": 0.88,
        "iso_code": "ISO-8785-INC",
        "color": "#ef4444",
        "cause": "Non-metallic slag or oxide particles entrapped during continuous casting.",
        "action": "Quarantine coil segment; perform ultrasonic subsurface check and review tundish slag control.",
    },
    "patches": {
        "display": "Patches",
        "domain": "metal",
        "severity_weight": 0.58,
        "iso_code": "ISO-8785-PAT",
        "color": "#eab308",
        "cause": "Residual mill scale or uneven pickling acid contact prior to cold reduction.",
        "action": "Verify pickling line acid concentration and descaling header pressure; re-pickle if superficial.",
    },
    "pitted_surface": {
        "display": "Pitted Surface",
        "domain": "metal",
        "severity_weight": 0.84,
        "iso_code": "ISO-8785-PIT",
        "color": "#ec4899",
        "cause": "Localized corrosion, over-pickling, or rolled-in scale spalling.",
        "action": "Measure pit depth via profilometer; reject for Class-A exposed panels if density exceeds threshold.",
    },
    "rolled-in_scale": {
        "display": "Rolled-in Scale",
        "domain": "metal",
        "severity_weight": 0.76,
        "iso_code": "ISO-8785-RIS",
        "color": "#8b5cf6",
        "cause": "High-pressure rolling of primary or secondary oxide scale into strip substrate.",
        "action": "Calibrate high-pressure water descaler nozzles and check roll-bite temperature profile.",
    },
    "scratches": {
        "display": "Scratches",
        "domain": "metal",
        "severity_weight": 0.65,
        "iso_code": "ISO-8785-SCR",
        "color": "#06b6d4",
        "cause": "Mechanical abrasion from guide rollers, bridle rolls, or coiler tension mismatches.",
        "action": "Inspect conveyor guide rolls for burrs/seized bearings; polish or downgrade strip based on gauge loss.",
    },
    # --- Rust & Corrosion ---
    "rust": {
        "display": "Rust",
        "domain": "rust",
        "severity_weight": 0.82,
        "iso_code": "ISO-8501-RST",
        "color": "#ea580c",
        "cause": "Iron oxide formation due to moisture ingress, protective coating breakdown, or storage humidity.",
        "action": "Perform abrasive blast cleaning (Sa 2.5) or chemical rust conversion and apply anti-corrosion primer.",
    },
    "corrosion": {
        "display": "Surface Corrosion",
        "domain": "rust",
        "severity_weight": 0.82,
        "iso_code": "ISO-8501-COR",
        "color": "#dc2626",
        "cause": "Electrochemical oxidation on exposed metallic substrate in humid or saline atmosphere.",
        "action": "Measure remaining wall/plate thickness via ultrasonic gauge and schedule descaling & recoating.",
    },
    "iron_rust": {
        "display": "Iron Rust",
        "domain": "rust",
        "severity_weight": 0.84,
        "iso_code": "ISO-8501-FE",
        "color": "#c2410c",
        "cause": "Active ferric oxide scaling on carbon steel surfaces.",
        "action": "Wire-brush or blast-clean affected zone and verify environmental humidity < 50% RH in storage.",
    },
    "copper_corrosion": {
        "display": "Copper Corrosion",
        "domain": "rust",
        "severity_weight": 0.78,
        "iso_code": "ASTM-D610-CU",
        "color": "#14b8a6",
        "cause": "Cupric patina/verdigris oxidation from moisture or acidic flux residue.",
        "action": "Neutralize surface contamination with mild acid/solvent wash and apply passivating sealant.",
    },
    "corroded-part": {
        "display": "Corroded Component",
        "domain": "rust",
        "severity_weight": 0.85,
        "iso_code": "ISO-8501-PRT",
        "color": "#f97316",
        "cause": "Localized galvanic or crevice corrosion on fasteners, flanges, or structural joints.",
        "action": "Replace compromised fastener/part if cross-section loss exceeds 10%; isolate dissimilar metals.",
    },
    "mild-corrosion": {
        "display": "Mild Corrosion",
        "domain": "rust",
        "severity_weight": 0.45,
        "iso_code": "ASTM-D610-G7",
        "color": "#f59e0b",
        "cause": "Early-stage flash rust or superficial atmospheric oxidation.",
        "action": "Spot-clean with Scotch-Brite/passivation wipe and apply VCI protective film.",
    },
    "moderate-corrosion": {
        "display": "Moderate Corrosion",
        "domain": "rust",
        "severity_weight": 0.72,
        "iso_code": "ASTM-D610-G4",
        "color": "#f97316",
        "cause": "Progressive oxide flaking and coating blistering under environmental exposure.",
        "action": "Strip degraded coating, power-tool clean to St 3 / Sa 2.5, and recoat within 4 hours.",
    },
    "severe-corrosion": {
        "display": "Severe Corrosion",
        "domain": "rust",
        "severity_weight": 0.94,
        "iso_code": "ASTM-D610-G1",
        "color": "#b91c1c",
        "cause": "Deep structural delamination and heavy iron-oxide scaling.",
        "action": "REJECT / QUARANTINE component immediately; perform structural integrity & NDT thickness audit.",
    },
    # --- PCB Board Defects ---
    "missing_hole": {
        "display": "Missing Hole",
        "domain": "pcb",
        "severity_weight": 0.90,
        "iso_code": "IPC-600-MH",
        "color": "#ef4444",
        "cause": "Broken CNC drill bit or skipped Gerber drill coordinate during fabrication.",
        "action": "Hold PCB panel; verify CNC drill program and inspect spindle bit breakage sensor.",
    },
    "mouse_bite": {
        "display": "Mouse Bite",
        "domain": "pcb",
        "severity_weight": 0.74,
        "iso_code": "IPC-600-MB",
        "color": "#f97316",
        "cause": "Over-etching, photoresist delamination, or rough depaneling V-score breakout.",
        "action": "Measure minimum conductor width reduction; reject if trace width loss exceeds 20% (IPC Class 2).",
    },
    "open_circuit": {
        "display": "Open Circuit",
        "domain": "pcb",
        "severity_weight": 0.95,
        "iso_code": "IPC-600-OPN",
        "color": "#dc2626",
        "cause": "Copper trace discontinuity from film contamination, scratch, or over-etching.",
        "action": "REJECT board; audit photolithography artwork cleanliness and etching bath dwell time.",
    },
    "short": {
        "display": "Short (Trace Bridge)",
        "domain": "pcb",
        "severity_weight": 0.96,
        "iso_code": "IPC-600-SHT",
        "color": "#e11d48",
        "cause": "Residual copper bridge between adjacent nets from under-etching or solder bridging.",
        "action": "Quarantine board for electrical flying-probe check; inspect solder stencil aperture & etching chemistry.",
    },
    "short_circuit": {
        "display": "Short Circuit",
        "domain": "pcb",
        "severity_weight": 0.96,
        "iso_code": "IPC-A610-SC",
        "color": "#e11d48",
        "cause": "Solder bridge across IC pins or adjacent conductive pads during reflow.",
        "action": "Rework with flux and hot-air/wick under microscope; verify paste volume on SPI.",
    },
    "spur": {
        "display": "Copper Spur",
        "domain": "pcb",
        "severity_weight": 0.68,
        "iso_code": "IPC-600-SPR",
        "color": "#eab308",
        "cause": "Photoresist pinhole or developer residue leaving sharp copper protrusion.",
        "action": "Check minimum electrical clearance violation; trim or reject if spacing < IPC minimum.",
    },
    "spurious_copper": {
        "display": "Spurious Copper",
        "domain": "pcb",
        "severity_weight": 0.72,
        "iso_code": "IPC-600-SPC",
        "color": "#a855f7",
        "cause": "Incomplete copper etching leaving isolated conductive islands on laminate.",
        "action": "Inspect etchant spray nozzles and verify AOI clearance rules before solder mask application.",
    },
    "dry_joint": {
        "display": "Dry Solder Joint",
        "domain": "pcb",
        "severity_weight": 0.85,
        "iso_code": "IPC-A610-DJ",
        "color": "#f59e0b",
        "cause": "Insufficient reflow peak temperature, oxidized pad, or component vibration during solidification.",
        "action": "Reflow/touch-up solder joint with flux; audit reflow oven thermal profile.",
    },
    "incorrect_installation": {
        "display": "Misaligned / Wrong Part",
        "domain": "pcb",
        "severity_weight": 0.88,
        "iso_code": "IPC-A610-INS",
        "color": "#3b82f6",
        "cause": "Pick-and-place feeder error, tombstoning, or polarity reversal.",
        "action": "Verify BOM feeder setup and PnP vision alignment; rework component orientation.",
    },
    "pcb_damage": {
        "display": "PCB Substrate Damage",
        "domain": "pcb",
        "severity_weight": 0.92,
        "iso_code": "IPC-A610-DMG",
        "color": "#be123c",
        "cause": "Mechanical impact, delamination, or burnt FR-4 laminate.",
        "action": "REJECT assembly immediately; inspect depaneling fixture and handling trays.",
    },
    # --- Structural & Surface Cracks ---
    "crack": {
        "display": "Surface Crack",
        "domain": "crack",
        "severity_weight": 0.89,
        "iso_code": "ASTM-E165-CRK",
        "color": "#f43f5e",
        "cause": "Tensile stress concentration, fatigue cycling, thermal shock, or substrate shrinkage.",
        "action": "Measure crack length & aperture width; perform dye-penetrant or ultrasonic NDT inspection.",
    },
    # --- Defect-Free ---
    "normal": {
        "display": "Normal (Defect-Free)",
        "domain": "all",
        "severity_weight": 0.0,
        "iso_code": "QC-PASS-OK",
        "color": "#22c55e",
        "cause": "Surface conforms to nominal manufacturing and finish tolerances.",
        "action": "Release unit/batch to downstream processing or shipment.",
    },
}
