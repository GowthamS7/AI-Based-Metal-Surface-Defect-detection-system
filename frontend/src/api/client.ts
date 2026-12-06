import type {
  AnalyticsSummary,
  HealthResponse,
  HistoryItem,
  InspectionParams,
  InspectionResponse,
  QCComplianceReport,
  SampleItem,
} from '../types/qc';

const API_BASE = '/api/v1';

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchSamples(): Promise<SampleItem[]> {
  const res = await fetch(`${API_BASE}/samples`);
  if (!res.ok) throw new Error(`Failed to fetch NEU-DET samples (${res.status})`);
  return res.json();
}

export async function runInspection(params: InspectionParams): Promise<InspectionResponse> {
  const form = new FormData();
  if (params.file) {
    form.append('file', params.file);
  } else if (params.sample_filename) {
    form.append('sample_filename', params.sample_filename);
  }
  form.append('inspection_domain', params.inspection_domain);
  form.append('conf_threshold', String(params.conf_threshold));
  form.append('iou_threshold', String(params.iou_threshold));
  form.append('seg_threshold', String(params.seg_threshold));
  form.append('enable_resnet', String(params.enable_resnet));
  form.append('enable_unet', String(params.enable_unet));
  form.append('standard', params.standard);
  form.append('llm_provider', params.llm_provider);
  if (params.api_key) form.append('api_key', params.api_key);
  if (params.inspector_notes) form.append('inspector_notes', params.inspector_notes);

  const res = await fetch(`${API_BASE}/inspect`, {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `Inspection failed (${res.status})`);
  }
  return res.json();
}

export async function regenerateQCReport(payload: {
  inspection_id: string;
  filename: string;
  inspection_domain: string;
  standard: string;
  llm_provider: string;
  api_key?: string;
  inspector_notes?: string;
  detections: InspectionResponse['detections'];
  global_resnet: InspectionResponse['global_resnet'];
  defect_pixel_ratio_percent: number;
  class_coverage_percent: Record<string, number>;
}): Promise<QCComplianceReport> {
  const res = await fetch(`${API_BASE}/qc-report`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`QC report generation failed (${res.status})`);
  return res.json();
}

export async function fetchAnalytics(): Promise<AnalyticsSummary> {
  const res = await fetch(`${API_BASE}/analytics`);
  if (!res.ok) throw new Error(`Analytics fetch failed (${res.status})`);
  return res.json();
}

export async function fetchHistory(limit = 40): Promise<{ items: HistoryItem[] }> {
  const res = await fetch(`${API_BASE}/history?limit=${limit}`);
  if (!res.ok) throw new Error(`History fetch failed (${res.status})`);
  return res.json();
}

