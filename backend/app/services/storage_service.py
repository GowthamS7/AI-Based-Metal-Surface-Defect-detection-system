from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List

from app.config import DB_PATH, DEFECT_METADATA


class InspectionStorageService:
    """Persists QC inspections and computes aggregate analytics in SQLite."""

    def __init__(self) -> None:
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS inspections (
                    inspection_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    disposition TEXT NOT NULL,
                    severity_grade TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    defect_count INTEGER NOT NULL,
                    primary_defect TEXT NOT NULL,
                    unet_pixel_ratio REAL NOT NULL,
                    agreement_rate REAL NOT NULL,
                    total_ms REAL NOT NULL,
                    defect_classes_json TEXT NOT NULL,
                    qc_report_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_inspection(
        self,
        inspection_id: str,
        created_at: str,
        filename: str,
        disposition: str,
        severity_grade: str,
        risk_score: float,
        defect_classes: List[str],
        primary_defect: str,
        unet_pixel_ratio: float,
        agreement_rate: float,
        total_ms: float,
        qc_report_dict: Dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO inspections (
                    inspection_id, created_at, filename, disposition, severity_grade,
                    risk_score, defect_count, primary_defect, unet_pixel_ratio,
                    agreement_rate, total_ms, defect_classes_json, qc_report_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    inspection_id,
                    created_at,
                    filename,
                    disposition,
                    severity_grade,
                    risk_score,
                    len(defect_classes),
                    primary_defect,
                    unet_pixel_ratio,
                    agreement_rate,
                    total_ms,
                    json.dumps(defect_classes),
                    json.dumps(qc_report_dict),
                ),
            )
            conn.commit()

    def list_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT inspection_id, created_at, filename, disposition, severity_grade,
                       risk_score, defect_count, primary_defect, unet_pixel_ratio,
                       agreement_rate, total_ms, defect_classes_json, qc_report_json
                FROM inspections
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        result = []
        for r in rows:
            item = dict(r)
            item["defect_classes"] = json.loads(item.pop("defect_classes_json"))
            item["qc_report"] = json.loads(item.pop("qc_report_json"))
            result.append(item)
        return result

    def analytics_summary(self) -> Dict[str, Any]:
        history = self.list_history(limit=200)
        total = len(history)
        if total == 0:
            return {
                "total_inspections": 0,
                "pass_count": 0,
                "review_count": 0,
                "reject_count": 0,
                "pass_rate_percent": 0.0,
                "avg_risk_score": 0.0,
                "avg_latency_ms": 0.0,
                "avg_agreement_rate": 0.0,
                "defect_distribution": [],
                "disposition_breakdown": [],
                "recent_trend": [],
            }

        pass_count = sum(1 for h in history if h["disposition"] == "PASS")
        review_count = sum(1 for h in history if h["disposition"] == "CONDITIONAL_REVIEW")
        reject_count = sum(1 for h in history if h["disposition"] == "REJECT")

        class_counts: Dict[str, int] = {}
        for h in history:
            for cls_name in h["defect_classes"]:
                class_counts[cls_name] = class_counts.get(cls_name, 0) + 1

        defect_dist = [
            {
                "defect": DEFECT_METADATA.get(k, {}).get("display", k),
                "key": k,
                "count": v,
                "color": DEFECT_METADATA.get(k, {}).get("color", "#64748b"),
            }
            for k, v in sorted(class_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        return {
            "total_inspections": total,
            "pass_count": pass_count,
            "review_count": review_count,
            "reject_count": reject_count,
            "pass_rate_percent": round((pass_count / total) * 100.0, 1),
            "avg_risk_score": round(sum(h["risk_score"] for h in history) / total, 1),
            "avg_latency_ms": round(sum(h["total_ms"] for h in history) / total, 1),
            "avg_agreement_rate": round(sum(h["agreement_rate"] for h in history) / total, 1),
            "defect_distribution": defect_dist,
            "disposition_breakdown": [
                {"name": "PASS", "value": pass_count, "color": "#22c55e"},
                {"name": "REVIEW", "value": review_count, "color": "#f59e0b"},
                {"name": "REJECT", "value": reject_count, "color": "#ef4444"},
            ],
            "recent_trend": [
                {
                    "id": h["inspection_id"][:8],
                    "filename": h["filename"],
                    "risk_score": h["risk_score"],
                    "unet_coverage": h["unet_pixel_ratio"],
                }
                for h in reversed(history[:15])
            ],
        }


storage_service = InspectionStorageService()

