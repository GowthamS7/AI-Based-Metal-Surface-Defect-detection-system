export type InspectionDomain = 'metal_rust' | 'metal' | 'rust' | 'pcb' | 'crack' | 'all';

export interface BoundingBox {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  width: number;
  height: number;
}

export interface DetectionItem {
  id: number;
  detector_source: string;
  yolo_class: string;
  yolo_confidence: number;
  resnet_class: string;
  resnet_confidence: number;
  consensus: boolean;
  final_class: string;
  final_confidence: number;
  iso_code: string;
  color: string;
  bbox: BoundingBox;
  area_percent: number;
  crop_base64?: string | null;
}

export interface ResNetTopK {
  class: string;
  display_name: string;
  confidence: number;
}

export interface ResNetClassification {
  predicted_class: string;
  confidence: number;
  top_k: ResNetTopK[];
  latency_ms: number;
}

export interface UNetSegmentation {
  defect_pixel_ratio_percent: number;
  max_probability: number;
  class_coverage_percent: Record<string, number>;
  mask_png_base64: string;
  heatmap_png_base64: string;
  overlay_png_base64: string;
  latency_ms: number;
}

export interface StageTimings {
  yolo_ms: number;
  resnet_ms: number;
  unet_ms: number;
  llm_ms: number;
  total_ms: number;
}

export interface DefectFinding {
  defect_type: string;
  iso_code: string;
  count: number;
  peak_confidence: number;
  bbox_area_percent: number;
  severity: string;
}

export interface ChecklistItem {
  criterion: string;
  measured: string;
  passed: boolean;
}

export interface QCComplianceReport {
  report_id: string;
  timestamp_utc: string;
  standard: string;
  disposition: 'PASS' | 'CONDITIONAL_REVIEW' | 'REJECT' | string;
  severity_grade: string;
  overall_risk_score: number;
  executive_summary: string;
  defect_findings: DefectFinding[];
  root_cause_analysis: string;
  corrective_actions: string[];
  compliance_checklist: ChecklistItem[];
  llm_provider_used: string;
  markdown_report: string;
}

export interface InspectionResponse {
  inspection_id: string;
  filename: string;
  inspection_domain: string;
  image_width: number;
  image_height: number;
  original_png_base64: string;
  annotated_png_base64: string;
  detections: DetectionItem[];
  global_resnet: ResNetClassification;
  unet_segmentation: UNetSegmentation;
  timings: StageTimings;
  dual_stage_agreement_rate: number;
  qc_report: QCComplianceReport;
  model_provenance: Record<string, string>;
}

export interface SampleItem {
  id: string;
  filename: string;
  domain: string;
  defect_class: string;
  display_name: string;
  source: string;
  width: number;
  height: number;
  image_url: string;
}

export interface HealthResponse {
  status: string;
  models_loaded: boolean;
  provenance: Record<string, string>;
}

export interface HistoryItem {
  inspection_id: string;
  created_at: string;
  filename: string;
  disposition: string;
  severity_grade: string;
  risk_score: number;
  defect_count: number;
  primary_defect: string;
  unet_pixel_ratio: number;
  agreement_rate: number;
  total_ms: number;
  defect_classes: string[];
  qc_report: QCComplianceReport;
}

export interface AnalyticsSummary {
  total_inspections: number;
  pass_count: number;
  review_count: number;
  reject_count: number;
  pass_rate_percent: number;
  avg_risk_score: number;
  avg_latency_ms: number;
  avg_agreement_rate: number;
  defect_distribution: { defect: string; key: string; count: number; color: string }[];
  disposition_breakdown: { name: string; value: number; color: string }[];
  recent_trend: { id: string; filename: string; risk_score: number; unet_coverage: number }[];
}

export interface InspectionParams {
  file?: File;
  sample_filename?: string;
  inspection_domain: InspectionDomain;
  conf_threshold: number;
  iou_threshold: number;
  seg_threshold: number;
  enable_resnet: boolean;
  enable_unet: boolean;
  standard: string;
  llm_provider: string;
  api_key?: string;
  inspector_notes?: string;
}

