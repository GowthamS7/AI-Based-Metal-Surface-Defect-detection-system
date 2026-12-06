# MetalGuard AI — Multi-Domain Surface Defect & QC Reporting System

An end-to-end industrial inspection and Quality Control (QC) platform powered by **pretrained Hugging Face vision models** (zero training required), **FastAPI** microservices, and a **React + TypeScript + Tailwind** Command Center UI.

## Capabilities & Pretrained Models

| Domain | Stage / Model | Pretrained Hugging Face Repo | Standards Covered |
|---|---|---|---|
| **Metal Strip Defects** | Stage 1: YOLOv8s Detection | `Aarun-1/defect-detector-neu-det` | ISO 8785 / ASTM A480 |
| **Metal Verification** | Stage 2A: ResNet-50 Classifier | `mdsajjadullah/steel-surface-defect-detection-resnet50` | NEU-DET (6 Classes) |
| **Metal Segmentation** | Stage 2B: UNet (ResNet-50) | `pavan-yadav-sde/surface-defect-segmentation` | Pixel Mask + Heatmap |
| **Rust & Corrosion** | YOLO11-Seg Instance Masking | `Decizez/yolov-corrosion-detection` | ISO 8501-1 / ASTM D610 |
| **PCB Board Defects** | YOLOv8 Bare + YOLOv8m-Seg PCBA | `Tanishjain9/pcb-defect-detection-yolov8` & `keremberke/yolov8m-pcb-defect-segmentation` | IPC-A-610 / IPC-600 |
| **Surface Cracks** | YOLOv8-Seg Crack Masking | `OpenSistemas/YOLOv8-crack-seg` | ACI 224R / ASTM E165 |
| **QC Compliance Reports** | LLM Synthesis + Expert Engine | Gemini / OpenAI / Groq / Ollama + Offline Fallback | JSON / Markdown / Print |

> Model weights and sample datasets are downloaded and cached automatically on first startup.

## Setup (After `git clone`)

### 1. Backend Setup (Python 3.11 / 3.12)
```bat
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
```

### 2. Frontend Build (Node.js 18+)
```bat
cd frontend
npm install
npm run build
cd ..
```

### 3. Optional Environment Variables
Copy `.env.example` to `.env` if you want to configure Gemini, OpenAI, or Groq API keys (without a key, the built-in Industrial QC Expert Engine generates structured compliance reports offline).

## Running the App

### Windows One-Click (CMD or Explorer)
```bat
start_app.bat
```
Then open **http://127.0.0.1:8000** in your browser (Swagger API docs: **http://127.0.0.1:8000/docs**).

### Development Mode (Hot Reload)
```bat
start_dev.bat
```

### Optional Streamlit Testing Dashboard
```bat
backend\.venv\Scripts\streamlit.exe run backend\streamlit_app.py
```
