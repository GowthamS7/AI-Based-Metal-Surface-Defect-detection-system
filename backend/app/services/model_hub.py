from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import segmentation_models_pytorch as smp
import torch
import torch.nn as nn
from huggingface_hub import hf_hub_download, list_repo_files
from safetensors.torch import load_file as load_safetensors
from torchvision.models import ResNet50_Weights, resnet50
from ultralytics import YOLO

from app.config import NEU_DET_CLASSES, WEIGHTS_DIR, settings

logger = logging.getLogger(__name__)


def _normalize_label(raw: str) -> str:
    key = raw.strip().lower().replace(" ", "_")
    aliases = {
        "rolled_in_scale": "rolled-in_scale",
        "rolledin_scale": "rolled-in_scale",
        "pitting": "pitted_surface",
        "scratch": "scratches",
        "patch": "patches",
        "dry_joint": "dry_joint",
        "incorrect_installation": "incorrect_installation",
        "pcb_damage": "pcb_damage",
        "short_circuit": "short_circuit",
    }
    return aliases.get(key, key)


class ModelHub:
    """Downloads, caches, and initializes pretrained Metal, Rust, PCB, and Crack models."""

    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # Metal pipeline
        self.yolo_model: Optional[YOLO] = None
        self.resnet_model: Optional[nn.Module] = None
        self.unet_model: Optional[nn.Module] = None

        # Multi-domain specialists
        self.rust_model: Optional[YOLO] = None
        self.pcb_bare_model: Optional[YOLO] = None
        self.pcb_seg_model: Optional[YOLO] = None
        self.crack_model: Optional[YOLO] = None

        self.yolo_source: str = "unloaded"
        self.resnet_source: str = "unloaded"
        self.unet_source: str = "unloaded"
        self.rust_source: str = "unloaded"
        self.pcb_bare_source: str = "unloaded"
        self.pcb_seg_source: str = "unloaded"
        self.crack_source: str = "unloaded"

        self.unet_config: Dict[str, Any] = {
            "encoder_name": "resnet50",
            "in_channels": 3,
            "num_classes": 4,
            "image_size": [128, 800],
            "mean": [0.485, 0.456, 0.406],
            "std": [0.229, 0.224, 0.225],
            "thresholds": [0.3, 0.3, 0.3, 0.3],
        }
        self._loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def load_all(self) -> Dict[str, str]:
        if self._loaded:
            return self.provenance()

        self.yolo_model, self.yolo_source = self._load_yolo(
            (settings.yolo_hf_repo, settings.yolo_fallback_repo),
            ("best.pt", "weights/best.pt"),
            fallback_ultralytics="yolov8n.pt",
        )
        self.resnet_model, self.resnet_source = self._load_resnet()
        self.unet_model, self.unet_source = self._load_unet()

        # Specialists (Rust, PCB, Crack)
        self.rust_model, self.rust_source = self._load_yolo(
            (settings.rust_hf_repo,), ("Basic_YOLO11_v1.pt", "Lite_YOLO8_v1.pt")
        )
        self.pcb_bare_model, self.pcb_bare_source = self._load_yolo(
            (settings.pcb_bare_hf_repo,), ("best.pt",)
        )
        self.pcb_seg_model, self.pcb_seg_source = self._load_yolo(
            (settings.pcb_seg_hf_repo,), ("best.pt",)
        )
        self.crack_model, self.crack_source = self._load_yolo(
            (settings.crack_hf_repo,), ("yolov8n/weights/best.pt", "yolov8s/weights/best.pt", "best.pt")
        )

        self._loaded = True
        return self.provenance()

    def provenance(self) -> Dict[str, str]:
        return {
            "device": str(self.device),
            "stage1_yolov8": self.yolo_source,
            "stage2_resnet50": self.resnet_source,
            "stage2_unet": self.unet_source,
            "rust_yolo11_seg": self.rust_source,
            "pcb_bare_yolov8": self.pcb_bare_source,
            "pcb_seg_yolov8m": self.pcb_seg_source,
            "crack_yolov8_seg": self.crack_source,
        }

    def _download_matching_file(
        self, repo_id: str, extensions: tuple[str, ...], preferred_names: tuple[str, ...] = ()
    ) -> Optional[Path]:
        try:
            files = list_repo_files(repo_id=repo_id)
            candidates = [f for f in files if f.lower().endswith(extensions)]
            if not candidates:
                return None

            chosen = None
            for pref in preferred_names:
                for c in candidates:
                    if c.lower().endswith(pref.lower()):
                        chosen = c
                        break
                if chosen:
                    break
            if not chosen:
                chosen = candidates[0]

            local_path = hf_hub_download(
                repo_id=repo_id,
                filename=chosen,
                cache_dir=str(WEIGHTS_DIR),
            )
            return Path(local_path)
        except Exception as exc:
            logger.warning("Failed downloading from %s: %s", repo_id, exc)
            return None

    def _load_yolo(
        self,
        repos: tuple[str, ...],
        preferred_names: tuple[str, ...],
        fallback_ultralytics: Optional[str] = None,
    ) -> tuple[Optional[YOLO], str]:
        for repo in repos:
            pt_path = self._download_matching_file(repo, (".pt",), preferred_names)
            if pt_path and pt_path.exists():
                try:
                    model = YOLO(str(pt_path))
                    logger.info("Loaded YOLO model from %s (%s)", repo, pt_path.name)
                    return model, f"hf://{repo}/{pt_path.name}"
                except Exception as exc:
                    logger.warning("Could not load YOLO weights from %s: %s", pt_path, exc)

        if fallback_ultralytics:
            fallback = YOLO(fallback_ultralytics)
            return fallback, f"ultralytics://{fallback_ultralytics} (fallback)"
        return None, "unavailable"

    def _load_resnet(self) -> tuple[nn.Module, str]:
        repo = settings.resnet_hf_repo
        ckpt_path = self._download_matching_file(
            repo,
            (".pth", ".pt", ".bin", ".safetensors"),
            ("best_ResNet-50.pth", "resnet50.pth", "pytorch_model.bin", "model.safetensors"),
        )

        if ckpt_path and ckpt_path.exists():
            try:
                if ckpt_path.suffix == ".safetensors":
                    raw_state = load_safetensors(str(ckpt_path))
                else:
                    raw_state = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)

                if isinstance(raw_state, dict) and "state_dict" in raw_state:
                    state_dict = raw_state["state_dict"]
                elif isinstance(raw_state, dict) and "model_state_dict" in raw_state:
                    state_dict = raw_state["model_state_dict"]
                elif isinstance(raw_state, dict):
                    state_dict = raw_state
                else:
                    raw_state.eval().to(self.device)
                    return raw_state, f"hf://{repo}/{ckpt_path.name}"

                cleaned: Dict[str, torch.Tensor] = {}
                for k, v in state_dict.items():
                    nk = k.replace("module.", "").replace("model.", "", 1) if k.startswith(("module.", "model.")) else k
                    cleaned[nk] = v

                model = resnet50(weights=None)
                if "fc.1.weight" in cleaned:
                    model.fc = nn.Sequential(nn.Dropout(0.4), nn.Linear(2048, len(NEU_DET_CLASSES)))
                elif "fc.0.weight" in cleaned:
                    model.fc = nn.Sequential(nn.Linear(2048, len(NEU_DET_CLASSES)))
                else:
                    model.fc = nn.Linear(2048, len(NEU_DET_CLASSES))

                missing, unexpected = model.load_state_dict(cleaned, strict=False)
                logger.info(
                    "Loaded pretrained ResNet-50 from %s (missing=%d, unexpected=%d)",
                    repo,
                    len(missing),
                    len(unexpected),
                )
                model.eval().to(self.device)
                return model, f"hf://{repo}/{ckpt_path.name}"
            except Exception as exc:
                logger.warning("Failed loading ResNet-50 checkpoint %s: %s", ckpt_path, exc)

        model = resnet50(weights=ResNet50_Weights.IMAGENET1K_V2)
        model.fc = nn.Linear(model.fc.in_features, len(NEU_DET_CLASSES))
        model.eval().to(self.device)
        return model, "torchvision://resnet50-imagenet-fallback"

    def _load_unet(self) -> tuple[nn.Module, str]:
        repo = settings.unet_hf_repo
        try:
            cfg_path = hf_hub_download(
                repo_id=repo, filename="config.json", cache_dir=str(WEIGHTS_DIR)
            )
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                if "input_size" in cfg:
                    self.unet_config["image_size"] = cfg["input_size"]
                if isinstance(cfg.get("normalization"), dict):
                    self.unet_config["mean"] = cfg["normalization"].get("mean", self.unet_config["mean"])
                    self.unet_config["std"] = cfg["normalization"].get("std", self.unet_config["std"])
                self.unet_config.update(cfg)
        except Exception:
            pass

        ckpt_path = self._download_matching_file(
            repo,
            (".pth", ".safetensors", ".pt", ".bin"),
            ("ckpt_resnet50_bal_r2.pth", "model.safetensors", "best.pth", "pytorch_model.bin"),
        )

        encoder_name = self.unet_config.get("encoder_name", "resnet50")
        in_channels = int(self.unet_config.get("in_channels", 3))
        num_classes = int(self.unet_config.get("num_classes", 4))

        model = smp.Unet(
            encoder_name=encoder_name,
            encoder_weights=None if ckpt_path else "imagenet",
            in_channels=in_channels,
            classes=num_classes,
        )

        if ckpt_path and ckpt_path.exists():
            try:
                if ckpt_path.suffix == ".safetensors":
                    state_dict = load_safetensors(str(ckpt_path))
                else:
                    raw = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
                    state_dict = raw.get("state_dict", raw) if isinstance(raw, dict) else raw

                missing, unexpected = model.load_state_dict(state_dict, strict=False)
                logger.info(
                    "Loaded pretrained UNet (%s) from %s (missing=%d, unexpected=%d)",
                    encoder_name,
                    repo,
                    len(missing),
                    len(unexpected),
                )
                model.eval().to(self.device)
                return model, f"hf://{repo}/{ckpt_path.name}"
            except Exception as exc:
                logger.warning("Failed loading UNet checkpoint %s: %s", ckpt_path, exc)

        model = smp.Unet(
            encoder_name="resnet18",
            encoder_weights="imagenet",
            in_channels=3,
            classes=4,
        )
        model.eval().to(self.device)
        return model, "smp://unet-resnet18-imagenet-fallback"


model_hub = ModelHub()
