from __future__ import annotations

import base64
import io
import time
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import torch
from PIL import Image
from torchvision import transforms

from app.config import DEFECT_METADATA, NEU_DET_CLASSES, UNET_CLASSES
from app.schemas import (
    BoundingBox,
    DetectionItem,
    ResNetClassification,
    StageTimings,
    UNetSegmentation,
)
from app.services.model_hub import _normalize_label, model_hub


_RESNET_TRANSFORM = transforms.Compose(
    [
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ]
)

# Non-defect context objects inside corrosion repo that shouldn't trigger defect alerts
_IGNORED_LABELS = {"car"}


def _encode_png_base64(img_rgb: np.ndarray) -> str:
    pil_img = Image.fromarray(img_rgb)
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _encode_rgba_png_base64(img_rgba: np.ndarray) -> str:
    pil_img = Image.fromarray(img_rgba, mode="RGBA")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


class DualStageVisionPipeline:
    """
    Multi-domain dual-stage vision pipeline:
      - Metal Defects: YOLOv8s (NEU-DET) + ResNet-50 verification + UNet (ResNet-50) segmentation
      - Rust & Corrosion: YOLO11-Seg (Decizez/yolov-corrosion-detection)
      - PCB Board Defects: YOLOv8 (Tanishjain9 bare PCB) + YOLOv8m-Seg (keremberke PCBA)
      - Surface Cracks: YOLOv8-Seg (OpenSistemas/YOLOv8-crack-seg)
    """

    def run_resnet_on_pil(self, pil_img: Image.Image) -> Tuple[str, float, List[Dict[str, Any]]]:
        tensor = _RESNET_TRANSFORM(pil_img.convert("RGB")).unsqueeze(0).to(model_hub.device)
        with torch.inference_mode():
            logits = model_hub.resnet_model(tensor)
            probs = torch.softmax(logits[0], dim=0).cpu().numpy()

        indices = np.argsort(probs)[::-1]
        top_k = [
            {
                "class": NEU_DET_CLASSES[idx],
                "display_name": DEFECT_METADATA[NEU_DET_CLASSES[idx]]["display"],
                "confidence": round(float(probs[idx]), 4),
            }
            for idx in indices[:4]
        ]
        best_idx = int(indices[0])
        return NEU_DET_CLASSES[best_idx], float(probs[best_idx]), top_k

    def _predict_yolo_model(
        self,
        model: Any,
        source_name: str,
        domain_tag: str,
        img_rgb: np.ndarray,
        conf_threshold: float,
        iou_threshold: float,
    ) -> Tuple[List[Dict[str, Any]], Optional[np.ndarray]]:
        if model is None:
            return [], None

        h, w = img_rgb.shape[:2]
        img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
        results = model.predict(
            source=img_bgr,
            conf=conf_threshold,
            iou=iou_threshold,
            verbose=False,
        )
        raw_boxes: List[Dict[str, Any]] = []
        seg_mask_accum: Optional[np.ndarray] = None

        if results:
            res = results[0]
            names = res.names or {}
            masks_obj = getattr(res, "masks", None)
            mask_data = masks_obj.data.cpu().numpy() if masks_obj is not None else None

            if res.boxes is not None:
                for b_idx, box in enumerate(res.boxes):
                    cls_id = int(box.cls[0].item())
                    raw_label = str(names.get(cls_id, "unknown"))
                    norm_label = _normalize_label(raw_label)
                    if norm_label in _IGNORED_LABELS:
                        continue
                    conf = float(box.conf[0].item())
                    x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
                    raw_boxes.append(
                        {
                            "detector_source": source_name,
                            "domain": domain_tag,
                            "label": norm_label,
                            "confidence": conf,
                            "x1": x1,
                            "y1": y1,
                            "x2": x2,
                            "y2": y2,
                        }
                    )
                    if mask_data is not None and b_idx < mask_data.shape[0]:
                        m_resized = cv2.resize(
                            mask_data[b_idx].astype(np.float32),
                            (w, h),
                            interpolation=cv2.INTER_LINEAR,
                        )
                        if seg_mask_accum is None:
                            seg_mask_accum = np.zeros((h, w), dtype=np.float32)
                        seg_mask_accum = np.maximum(
                            seg_mask_accum, m_resized * min(1.0, 0.45 + 0.55 * conf)
                        )

        return raw_boxes, seg_mask_accum

    def run_yolo(
        self,
        img_rgb: np.ndarray,
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        inspection_domain: str = "metal_rust",
    ) -> Tuple[List[Dict[str, Any]], Dict[str, np.ndarray], float]:
        t0 = time.perf_counter()
        domain = inspection_domain.lower().strip()

        all_boxes: List[Dict[str, Any]] = []
        extra_masks: Dict[str, np.ndarray] = {}

        if domain in ("metal", "metal_rust", "all"):
            boxes, _ = self._predict_yolo_model(
                model_hub.yolo_model,
                "YOLOv8-Metal",
                "metal",
                img_rgb,
                conf_threshold,
                iou_threshold,
            )
            all_boxes.extend(boxes)

        if domain in ("rust", "metal_rust", "all"):
            boxes, r_mask = self._predict_yolo_model(
                model_hub.rust_model,
                "YOLO11-Rust",
                "rust",
                img_rgb,
                conf_threshold,
                iou_threshold,
            )
            all_boxes.extend(boxes)
            if r_mask is not None:
                extra_masks["rust"] = r_mask

        if domain in ("pcb", "all"):
            boxes_bare, _ = self._predict_yolo_model(
                model_hub.pcb_bare_model,
                "YOLOv8-PCB",
                "pcb",
                img_rgb,
                conf_threshold,
                iou_threshold,
            )
            boxes_seg, p_mask = self._predict_yolo_model(
                model_hub.pcb_seg_model,
                "YOLOv8-PCBA-Seg",
                "pcb",
                img_rgb,
                max(0.18, conf_threshold - 0.05),
                iou_threshold,
            )
            all_boxes.extend(boxes_bare)
            all_boxes.extend(boxes_seg)
            if p_mask is not None:
                extra_masks["pcb"] = p_mask

        if domain in ("crack", "all"):
            boxes_crack, c_mask = self._predict_yolo_model(
                model_hub.crack_model,
                "YOLOv8-Crack-Seg",
                "crack",
                img_rgb,
                conf_threshold,
                iou_threshold,
            )
            all_boxes.extend(boxes_crack)
            if c_mask is not None:
                extra_masks["crack"] = c_mask

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return all_boxes, extra_masks, elapsed_ms

    def run_unet(
        self,
        img_rgb: np.ndarray,
        seg_threshold: float = 0.35,
        roi_boxes: Optional[List[Dict[str, Any]]] = None,
        extra_masks: Optional[Dict[str, np.ndarray]] = None,
        inspection_domain: str = "metal_rust",
    ) -> Tuple[UNetSegmentation, np.ndarray]:
        t0 = time.perf_counter()
        h_orig, w_orig = img_rgb.shape[:2]
        domain = inspection_domain.lower().strip()

        # 4 base UNet channels + optional domain channels (rust, crack, pcb)
        channel_names = list(UNET_CLASSES) + ["rust_corrosion", "crack", "pcb_defect"]
        probs_orig = np.zeros((len(channel_names), h_orig, w_orig), dtype=np.float32)

        # Run UNet (ResNet-50) for metal & multi-surface inspections
        if domain in ("metal", "metal_rust", "all") and model_hub.unet_model is not None:
            cfg = model_hub.unet_config
            target_h, target_w = (128, 800)
            if isinstance(cfg.get("image_size"), list) and len(cfg["image_size"]) == 2:
                target_h, target_w = int(cfg["image_size"][0]), int(cfg["image_size"][1])

            mean = np.array(cfg.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32)
            std = np.array(cfg.get("std", [0.229, 0.224, 0.225]), dtype=np.float32)

            resized = cv2.resize(img_rgb, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
            normed = (resized.astype(np.float32) / 255.0 - mean) / std
            tensor = torch.from_numpy(normed.transpose(2, 0, 1)).unsqueeze(0).to(model_hub.device)

            with torch.inference_mode():
                logits = model_hub.unet_model(tensor)
                probs = torch.sigmoid(logits[0]).cpu().numpy()

            for c in range(min(4, probs.shape[0])):
                probs_orig[c] = cv2.resize(
                    probs[c], (w_orig, h_orig), interpolation=cv2.INTER_LINEAR
                )

        # Merge native YOLO instance segmentation masks (Rust YOLO11-Seg, Crack YOLOv8-Seg, PCBA-Seg)
        if extra_masks:
            if "rust" in extra_masks:
                probs_orig[4] = np.maximum(probs_orig[4], extra_masks["rust"])
            if "crack" in extra_masks:
                probs_orig[5] = np.maximum(probs_orig[5], extra_masks["crack"])
            if "pcb" in extra_masks:
                probs_orig[6] = np.maximum(probs_orig[6], extra_masks["pcb"])

        # ROI-guided saliency refinement for box-only detections (NEU-DET / Bare PCB)
        if roi_boxes:
            gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
            local_blur = cv2.GaussianBlur(gray, (21, 21), 0)
            lap = np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3))
            diff = np.abs(gray - local_blur)
            saliency = 0.65 * (diff / (np.max(diff) + 1e-5)) + 0.35 * (lap / (np.max(lap) + 1e-5))
            saliency = cv2.GaussianBlur(saliency, (5, 5), 0)
            if float(np.max(saliency)) > 0:
                saliency = saliency / float(np.max(saliency))

            label_to_ch = {
                "pitted_surface": 0,
                "inclusion": 1,
                "scratches": 2,
                "crazing": 2,
                "patches": 3,
                "rolled-in_scale": 3,
            }
            for rb in roi_boxes:
                lbl = rb.get("label", "")
                dom = rb.get("domain", "metal")
                if lbl == "normal":
                    continue
                if dom == "rust" and extra_masks and "rust" in extra_masks:
                    continue
                if dom == "crack" and extra_masks and "crack" in extra_masks:
                    continue

                x1 = max(0, int(round(rb["x1"])))
                y1 = max(0, int(round(rb["y1"])))
                x2 = min(w_orig, int(round(rb["x2"])))
                y2 = min(h_orig, int(round(rb["y2"])))
                if x2 <= x1 + 2 or y2 <= y1 + 2:
                    continue

                roi_sal = saliency[y1:y2, x1:x2]
                adaptive_cut = float(np.percentile(roi_sal, 58))
                roi_prob = np.clip((roi_sal - adaptive_cut) / max(1e-4, 1.0 - adaptive_cut), 0.0, 1.0)
                roi_prob = roi_prob * min(0.95, 0.55 + 0.45 * float(rb.get("confidence", 0.5)))

                if dom == "pcb":
                    ch_idx = 6
                elif dom == "rust":
                    ch_idx = 4
                elif dom == "crack":
                    ch_idx = 5
                else:
                    ch_idx = label_to_ch.get(lbl, 2)

                probs_orig[ch_idx, y1:y2, x1:x2] = np.maximum(
                    probs_orig[ch_idx, y1:y2, x1:x2], roi_prob
                )

        max_prob_map = np.max(probs_orig, axis=0)
        binary_union = max_prob_map >= seg_threshold
        total_pixels = float(h_orig * w_orig)
        defect_ratio = (float(np.sum(binary_union)) / total_pixels) * 100.0

        class_colors = [
            (236, 72, 153),   # pitting
            (239, 68, 68),    # inclusion
            (6, 182, 212),    # scratch
            (234, 179, 8),    # patch
            (234, 88, 12),    # rust_corrosion - burnt orange
            (244, 63, 94),    # crack - rose
            (168, 85, 247),   # pcb_defect - purple
        ]
        class_coverage: Dict[str, float] = {}
        mask_rgba = np.zeros((h_orig, w_orig, 4), dtype=np.uint8)
        dominant_cls = np.argmax(probs_orig, axis=0)

        for idx, cname in enumerate(channel_names):
            cls_mask = probs_orig[idx] >= seg_threshold
            pct = round((float(np.sum(cls_mask)) / total_pixels) * 100.0, 3)
            if idx < 4 or pct > 0.0:
                class_coverage[cname] = pct
            paint = binary_union & (dominant_cls == idx)
            r, g, b = class_colors[idx % len(class_colors)]
            mask_rgba[paint] = [r, g, b, 155]

        heat_uint8 = np.clip(max_prob_map * 255.0, 0, 255).astype(np.uint8)
        heat_bgr = cv2.applyColorMap(heat_uint8, cv2.COLORMAP_INFERNO)
        heat_rgb = cv2.cvtColor(heat_bgr, cv2.COLOR_BGR2RGB)
        heatmap_blend = cv2.addWeighted(img_rgb, 0.52, heat_rgb, 0.48, 0)

        alpha = mask_rgba[:, :, 3:4].astype(np.float32) / 255.0
        overlay_rgb = (
            img_rgb.astype(np.float32) * (1.0 - alpha)
            + mask_rgba[:, :, :3].astype(np.float32) * alpha
        ).astype(np.uint8)

        contours, _ = cv2.findContours(
            binary_union.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        cv2.drawContours(overlay_rgb, contours, -1, (255, 255, 255), 1)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        seg = UNetSegmentation(
            defect_pixel_ratio_percent=round(defect_ratio, 3),
            max_probability=round(float(np.max(max_prob_map)), 4),
            class_coverage_percent=class_coverage,
            mask_png_base64=_encode_rgba_png_base64(mask_rgba),
            heatmap_png_base64=_encode_png_base64(heatmap_blend),
            overlay_png_base64=_encode_png_base64(overlay_rgb),
            latency_ms=round(elapsed_ms, 2),
        )
        return seg, overlay_rgb

    def inspect(
        self,
        pil_img: Image.Image,
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        seg_threshold: float = 0.35,
        enable_resnet: bool = True,
        enable_unet: bool = True,
        inspection_domain: str = "metal_rust",
    ) -> Dict[str, Any]:
        model_hub.load_all()
        rgb_img = np.array(pil_img.convert("RGB"))
        h, w = rgb_img.shape[:2]

        # Stage 1: Specialist YOLO Detection / Instance Segmentation
        raw_boxes, extra_masks, yolo_ms = self.run_yolo(
            rgb_img,
            conf_threshold=conf_threshold,
            iou_threshold=iou_threshold,
            inspection_domain=inspection_domain,
        )

        # Stage 2A: ResNet-50 Verification (active for metal boxes & global steel frame)
        t_res = time.perf_counter()
        global_cls, global_conf, global_topk = self.run_resnet_on_pil(pil_img)

        detections: List[DetectionItem] = []
        annotated = rgb_img.copy()
        agreements = 0
        metal_box_count = 0

        for idx, b in enumerate(raw_boxes, start=1):
            x1 = max(0, int(round(b["x1"])))
            y1 = max(0, int(round(b["y1"])))
            x2 = min(w, int(round(b["x2"])))
            y2 = min(h, int(round(b["y2"])))
            bw = max(1, x2 - x1)
            bh = max(1, y2 - y1)
            area_pct = (float(bw * bh) / float(w * h)) * 100.0

            yolo_cls = b["label"]
            yolo_conf = float(b["confidence"])
            dom = b.get("domain", "metal")
            det_source = b.get("detector_source", "YOLOv8-Metal")

            crop_b64 = None
            if bw >= 8 and bh >= 8:
                crop_pil = pil_img.crop((x1, y1, x2, y2))
                crop_b64 = _encode_png_base64(np.array(crop_pil.resize((96, 96))))
            else:
                crop_pil = pil_img

            if dom == "metal" and enable_resnet:
                res_cls, res_conf, _ = self.run_resnet_on_pil(crop_pil)
                if yolo_cls == "normal":
                    consensus = False
                    final_cls = "normal"
                    final_conf = yolo_conf
                else:
                    metal_box_count += 1
                    consensus = yolo_cls == res_cls
                    if consensus:
                        agreements += 1
                        final_cls = yolo_cls
                        final_conf = min(0.99, 0.65 * yolo_conf + 0.35 * res_conf)
                    elif res_conf > yolo_conf + 0.22 and res_conf > 0.72:
                        final_cls = res_cls
                        final_conf = 0.55 * res_conf + 0.45 * yolo_conf
                    else:
                        final_cls = yolo_cls
                        final_conf = yolo_conf
            else:
                # Specialist domain (Rust / PCB / Crack): preserve specialist label directly
                res_cls = yolo_cls
                res_conf = yolo_conf
                consensus = True
                final_cls = yolo_cls
                final_conf = yolo_conf
                if yolo_cls != "normal":
                    metal_box_count += 1
                    agreements += 1

            meta = DEFECT_METADATA.get(
                final_cls,
                {
                    "display": final_cls.replace("_", " ").title(),
                    "iso_code": f"QC-{final_cls[:4].upper()}",
                    "color": "#38bdf8",
                },
            )
            color_hex = meta["color"]
            rgb_color = _hex_to_rgb(color_hex)

            cv2.rectangle(annotated, (x1, y1), (x2, y2), rgb_color, 2)
            label_text = f"#{idx} {meta['display']} {final_conf * 100:.0f}%"
            (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
            ty1 = max(0, y1 - th - 8)
            cv2.rectangle(annotated, (x1, ty1), (x1 + tw + 8, ty1 + th + 8), rgb_color, -1)
            cv2.putText(
                annotated,
                label_text,
                (x1 + 4, ty1 + th + 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                (15, 23, 42),
                1,
                cv2.LINE_AA,
            )

            detections.append(
                DetectionItem(
                    id=idx,
                    detector_source=det_source,
                    yolo_class=yolo_cls,
                    yolo_confidence=round(yolo_conf, 4),
                    resnet_class=res_cls,
                    resnet_confidence=round(res_conf, 4),
                    consensus=consensus,
                    final_class=final_cls,
                    final_confidence=round(final_conf, 4),
                    iso_code=meta["iso_code"],
                    color=color_hex,
                    bbox=BoundingBox(
                        x1=round(b["x1"], 1),
                        y1=round(b["y1"], 1),
                        x2=round(b["x2"], 1),
                        y2=round(b["y2"], 1),
                        width=round(float(bw), 1),
                        height=round(float(bh), 1),
                    ),
                    area_percent=round(area_pct, 2),
                    crop_base64=crop_b64,
                )
            )

        resnet_ms = (time.perf_counter() - t_res) * 1000.0
        global_resnet = ResNetClassification(
            predicted_class=global_cls,
            confidence=round(global_conf, 4),
            top_k=global_topk,
            latency_ms=round(resnet_ms, 2),
        )

        # Stage 2B: Pixel Segmentation (UNet + Specialist Instance Masks)
        if enable_unet:
            unet_seg, _ = self.run_unet(
                rgb_img,
                seg_threshold=seg_threshold,
                roi_boxes=raw_boxes,
                extra_masks=extra_masks,
                inspection_domain=inspection_domain,
            )
        else:
            empty_rgba = np.zeros((h, w, 4), dtype=np.uint8)
            empty_b64 = _encode_rgba_png_base64(empty_rgba)
            orig_b64 = _encode_png_base64(rgb_img)
            unet_seg = UNetSegmentation(
                defect_pixel_ratio_percent=0.0,
                max_probability=0.0,
                class_coverage_percent={c: 0.0 for c in UNET_CLASSES},
                mask_png_base64=empty_b64,
                heatmap_png_base64=orig_b64,
                overlay_png_base64=orig_b64,
                latency_ms=0.0,
            )

        agreement_rate = (
            round((agreements / metal_box_count) * 100.0, 1) if metal_box_count else 100.0
        )

        return {
            "width": w,
            "height": h,
            "original_png_base64": _encode_png_base64(rgb_img),
            "annotated_png_base64": _encode_png_base64(annotated),
            "detections": detections,
            "global_resnet": global_resnet,
            "unet_segmentation": unet_seg,
            "timings": StageTimings(
                yolo_ms=round(yolo_ms, 2),
                resnet_ms=round(resnet_ms, 2),
                unet_ms=unet_seg.latency_ms,
                llm_ms=0.0,
                total_ms=round(yolo_ms + resnet_ms + unet_seg.latency_ms, 2),
            ),
            "dual_stage_agreement_rate": agreement_rate,
            "model_provenance": model_hub.provenance(),
        }


vision_pipeline = DualStageVisionPipeline()
