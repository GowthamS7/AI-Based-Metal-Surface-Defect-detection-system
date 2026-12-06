from __future__ import annotations

import json
import logging
import zipfile
from pathlib import Path
from typing import List, Optional

from datasets import load_dataset
from huggingface_hub import hf_hub_download, list_repo_files
from PIL import Image

from app.config import DEFECT_METADATA, NEU_DET_CLASSES, SAMPLES_DIR, settings
from app.schemas import SampleItem

logger = logging.getLogger(__name__)
MANIFEST_PATH = SAMPLES_DIR / "manifest.json"


class DatasetSampleService:
    """Fetches and caches real industrial sample images for Metal, Rust, PCB, and Crack domains."""

    def ensure_samples(self, per_class: int = 2) -> List[SampleItem]:
        if MANIFEST_PATH.exists():
            try:
                raw = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
                items = [SampleItem(**row) for row in raw]
                domains_present = {i.domain for i in items}
                if (
                    {"metal", "rust", "pcb", "crack"}.issubset(domains_present)
                    and all((SAMPLES_DIR / item.filename).exists() for item in items)
                ):
                    return items
            except Exception:
                pass

        items: List[SampleItem] = []
        items.extend(self._ensure_metal_samples(per_class=per_class))
        items.extend(self._ensure_rust_samples())
        items.extend(self._ensure_pcb_samples())
        items.extend(self._ensure_crack_samples())

        if items:
            MANIFEST_PATH.write_text(
                json.dumps([i.model_dump() for i in items], indent=2), encoding="utf-8"
            )
        return items

    def _make_item(
        self,
        sample_id: str,
        filename: str,
        domain: str,
        defect_class: str,
        display_name: str,
        source: str,
    ) -> Optional[SampleItem]:
        p = SAMPLES_DIR / filename
        if not p.exists():
            return None
        with Image.open(p) as im:
            w, h = im.size
        return SampleItem(
            id=sample_id,
            filename=filename,
            domain=domain,
            defect_class=defect_class,
            display_name=display_name,
            source=source,
            width=w,
            height=h,
            image_url=f"/api/v1/samples/{filename}",
        )

    def _ensure_metal_samples(self, per_class: int = 2) -> List[SampleItem]:
        collected: List[SampleItem] = []
        # Use already-cached NEU-DET images if present
        existing = [
            f for f in SAMPLES_DIR.glob("neudet_*.jpg")
        ]
        if len(existing) >= len(NEU_DET_CLASSES):
            for cls_name in NEU_DET_CLASSES:
                for idx in range(1, per_class + 1):
                    fname = f"neudet_{cls_name}_{idx}.jpg"
                    meta = DEFECT_METADATA.get(cls_name, DEFECT_METADATA["scratches"])
                    item = self._make_item(
                        f"metal_{cls_name}_{idx}",
                        fname,
                        "metal",
                        cls_name,
                        meta["display"],
                        f"hf://{settings.neu_det_dataset_repo}",
                    )
                    if item:
                        collected.append(item)
            if collected:
                return collected

        try:
            all_files = list_repo_files(
                repo_id=settings.neu_det_dataset_repo, repo_type="dataset"
            )
            img_files = [
                f
                for f in all_files
                if f.lower().endswith((".jpg", ".jpeg", ".png", ".bmp"))
            ]
            for cls_name in NEU_DET_CLASSES:
                matches = [
                    f for f in img_files if Path(f).name.lower().startswith(cls_name.lower())
                ]
                picked = (
                    matches[:per_class]
                    if len(matches) <= per_class
                    else [matches[0], matches[min(10, len(matches) - 1)]]
                )
                for idx, remote_path in enumerate(picked, start=1):
                    dl_path = hf_hub_download(
                        repo_id=settings.neu_det_dataset_repo,
                        repo_type="dataset",
                        filename=remote_path,
                    )
                    out_name = f"neudet_{cls_name}_{idx}.jpg"
                    with Image.open(dl_path) as im:
                        im.convert("RGB").save(SAMPLES_DIR / out_name, format="JPEG", quality=95)
                    meta = DEFECT_METADATA.get(cls_name, DEFECT_METADATA["scratches"])
                    item = self._make_item(
                        f"metal_{cls_name}_{idx}",
                        out_name,
                        "metal",
                        cls_name,
                        meta["display"],
                        f"hf://{settings.neu_det_dataset_repo}",
                    )
                    if item:
                        collected.append(item)
        except Exception as exc:
            logger.warning("Failed fetching metal samples: %s", exc)
        return collected

    def _ensure_rust_samples(self) -> List[SampleItem]:
        collected: List[SampleItem] = []
        targets = ["rust_sample_1.jpg", "rust_sample_2.jpg"]
        if not all((SAMPLES_DIR / t).exists() for t in targets):
            try:
                ds = load_dataset("Francesco/corrosion-bi3q3", split="train", streaming=True)
                for i, row in enumerate(ds):
                    if i >= 2:
                        break
                    row["image"].convert("RGB").save(
                        SAMPLES_DIR / targets[i], format="JPEG", quality=95
                    )
            except Exception as exc:
                logger.warning("Failed fetching rust samples: %s", exc)

        for idx, fname in enumerate(targets, 1):
            item = self._make_item(
                f"rust_{idx}",
                fname,
                "rust",
                "corrosion",
                f"Metal Corrosion #{idx}",
                "hf://Francesco/corrosion-bi3q3",
            )
            if item:
                collected.append(item)
        return collected

    def _ensure_pcb_samples(self) -> List[SampleItem]:
        collected: List[SampleItem] = []
        # 1. Bare PCB trace defect images from Yeongkwon/pcb-defect-coco
        bare_specs = [
            ("pcb_bare_missing_hole.jpg", "train/missing_hole01.jpg", "missing_hole", "PCB Missing Hole"),
            ("pcb_bare_short.jpg", "train/short01.jpg", "short", "PCB Trace Short"),
            ("pcb_bare_mouse_bite.jpg", "train/mouse_bite01.jpg", "mouse_bite", "PCB Mouse Bite"),
        ]
        try:
            coco_files = None
            for out_name, preferred_path, cls_name, disp in bare_specs:
                out_path = SAMPLES_DIR / out_name
                if not out_path.exists():
                    try:
                        dl = hf_hub_download(
                            repo_id="Yeongkwon/pcb-defect-coco",
                            filename=preferred_path,
                            repo_type="dataset",
                        )
                    except Exception:
                        if coco_files is None:
                            coco_files = list_repo_files(
                                "Yeongkwon/pcb-defect-coco", repo_type="dataset"
                            )
                        matches = [
                            f
                            for f in coco_files
                            if cls_name in f.lower() and f.lower().endswith((".jpg", ".png"))
                        ]
                        dl = (
                            hf_hub_download(
                                "Yeongkwon/pcb-defect-coco",
                                matches[0],
                                repo_type="dataset",
                            )
                            if matches
                            else None
                        )
                    if dl:
                        with Image.open(dl) as im:
                            im.convert("RGB").save(out_path, format="JPEG", quality=95)

                item = self._make_item(
                    f"pcb_{cls_name}",
                    out_name,
                    "pcb",
                    cls_name,
                    disp,
                    "hf://Yeongkwon/pcb-defect-coco",
                )
                if item:
                    collected.append(item)
        except Exception as exc:
            logger.warning("Failed fetching bare PCB samples: %s", exc)

        # 2. Assembled PCBA solder/placement images from keremberke/pcb-defect-segmentation
        pcba_targets = ["pcb_pcba_1.jpg", "pcb_pcba_2.jpg"]
        if not all((SAMPLES_DIR / t).exists() for t in pcba_targets):
            try:
                zpath = hf_hub_download(
                    "keremberke/pcb-defect-segmentation",
                    "data/valid-mini.zip",
                    repo_type="dataset",
                )
                with zipfile.ZipFile(zpath) as zf:
                    imgs = [n for n in zf.namelist() if n.lower().endswith((".jpg", ".png"))][:2]
                    for idx, name in enumerate(imgs):
                        with zf.open(name) as f:
                            Image.open(f).convert("RGB").save(
                                SAMPLES_DIR / pcba_targets[idx], format="JPEG", quality=95
                            )
            except Exception as exc:
                logger.warning("Failed fetching PCBA samples: %s", exc)

        for idx, fname in enumerate(pcba_targets, 1):
            item = self._make_item(
                f"pcba_{idx}",
                fname,
                "pcb",
                "pcb_damage",
                f"PCBA Assembly #{idx}",
                "hf://keremberke/pcb-defect-segmentation",
            )
            if item:
                collected.append(item)
        return collected

    def _ensure_crack_samples(self) -> List[SampleItem]:
        collected: List[SampleItem] = []
        targets = ["crack_sample_1.jpg", "crack_sample_2.jpg"]
        if not all((SAMPLES_DIR / t).exists() for t in targets):
            try:
                ds = load_dataset("Vizuara/concrete-crack-dataset", split="train", streaming=True)
                saved = 0
                for i, row in enumerate(ds):
                    if i > 60 or saved >= 2:
                        break
                    lbl = row.get("label", 1)
                    if lbl in (1, "Positive", "positive", "crack", True) or i > 30:
                        row["image"].convert("RGB").save(
                            SAMPLES_DIR / targets[saved], format="JPEG", quality=95
                        )
                        saved += 1
            except Exception as exc:
                logger.warning("Failed fetching crack samples: %s", exc)

        for idx, fname in enumerate(targets, 1):
            item = self._make_item(
                f"crack_{idx}",
                fname,
                "crack",
                "crack",
                f"Surface Crack #{idx}",
                "hf://Vizuara/concrete-crack-dataset",
            )
            if item:
                collected.append(item)
        return collected

    def get_sample_path(self, filename: str) -> Optional[Path]:
        safe_name = Path(filename).name
        target = SAMPLES_DIR / safe_name
        return target if target.exists() and target.is_file() else None


dataset_service = DatasetSampleService()
