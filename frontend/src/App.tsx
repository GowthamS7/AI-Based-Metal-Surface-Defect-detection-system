import React, { useEffect, useState } from 'react';
import { AlertCircle } from 'lucide-react';
import {
  fetchAnalytics,
  fetchHealth,
  fetchHistory,
  fetchSamples,
  regenerateQCReport,
  runInspection,
} from './api/client';
import { AnalyticsDashboard } from './components/AnalyticsDashboard';
import { ArchitectureModal } from './components/ArchitectureModal';
import { HeaderBar } from './components/HeaderBar';
import { InspectionWorkbench } from './components/InspectionWorkbench';
import { MultiLayerCanvas } from './components/MultiLayerCanvas';
import { QCReportStudio } from './components/QCReportStudio';
import { StageBreakdown } from './components/StageBreakdown';
import type {
  AnalyticsSummary,
  HealthResponse,
  HistoryItem,
  InspectionDomain,
  InspectionResponse,
  SampleItem,
} from './types/qc';

export function App() {
  const [activeTab, setActiveTab] = useState<'workbench' | 'analytics' | 'architecture'>(
    'workbench'
  );
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [samples, setSamples] = useState<SampleItem[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedSample, setSelectedSample] = useState<SampleItem | null>(null);

  const [inspectionDomain, setInspectionDomain] = useState<InspectionDomain>('metal_rust');
  const [confThreshold, setConfThreshold] = useState(0.25);
  const [iouThreshold, setIouThreshold] = useState(0.45);
  const [segThreshold, setSegThreshold] = useState(0.35);
  const [enableResnet, setEnableResnet] = useState(true);
  const [enableUnet, setEnableUnet] = useState(true);
  const [standard, setStandard] = useState('auto');
  const [llmProvider, setLlmProvider] = useState('auto');
  const [apiKey, setApiKey] = useState('');
  const [inspectorNotes, setInspectorNotes] = useState('');

  const [loading, setLoading] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<InspectionResponse | null>(null);

  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);

  const loadAnalyticsAndHistory = async () => {
    try {
      const [a, h] = await Promise.all([fetchAnalytics(), fetchHistory()]);
      setAnalytics(a);
      setHistory(h.items);
    } catch {
      // Backend might still be warming up
    }
  };

  useEffect(() => {
    let active = true;
    const bootstrap = async () => {
      try {
        const [hRes, sRes] = await Promise.all([fetchHealth(), fetchSamples()]);
        if (!active) return;
        setHealth(hRes);
        setSamples(sRes);
        if (sRes.length > 0) {
          setSelectedSample(sRes[0]);
        }
        await loadAnalyticsAndHistory();
      } catch (err) {
        if (!active) return;
        setError(err instanceof Error ? err.message : 'Unable to reach FastAPI backend.');
      }
    };
    bootstrap();
    return () => {
      active = false;
    };
  }, []);

  const handleSelectFile = (file: File) => {
    setSelectedFile(file);
    setSelectedSample(null);
    setPreviewUrl(URL.createObjectURL(file));
    setError(null);
  };

  const handleSelectSample = (sample: SampleItem) => {
    setSelectedFile(null);
    setPreviewUrl(null);
    setSelectedSample(sample);
    if (inspectionDomain !== 'all') {
      if (sample.domain === 'metal') setInspectionDomain('metal_rust');
      else if (sample.domain === 'rust') setInspectionDomain('rust');
      else if (sample.domain === 'pcb') setInspectionDomain('pcb');
      else if (sample.domain === 'crack') setInspectionDomain('crack');
    }
    setError(null);
  };

  const handleRunInspection = async () => {
    if (!selectedFile && !selectedSample) return;
    setLoading(true);
    setError(null);
    try {
      const res = await runInspection({
        file: selectedFile || undefined,
        sample_filename: !selectedFile ? selectedSample?.filename : undefined,
        inspection_domain: inspectionDomain,
        conf_threshold: confThreshold,
        iou_threshold: iouThreshold,
        seg_threshold: segThreshold,
        enable_resnet: enableResnet,
        enable_unet: enableUnet,
        standard,
        llm_provider: llmProvider,
        api_key: apiKey || undefined,
        inspector_notes: inspectorNotes || undefined,
      });
      setResult(res);
      await loadAnalyticsAndHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Inspection failed');
    } finally {
      setLoading(false);
    }
  };

  const handleRegenerateReport = async () => {
    if (!result) return;
    setRegenerating(true);
    setError(null);
    try {
      const updated = await regenerateQCReport({
        inspection_id: result.inspection_id,
        filename: result.filename,
        inspection_domain: result.inspection_domain || inspectionDomain,
        standard,
        llm_provider: llmProvider,
        api_key: apiKey || undefined,
        inspector_notes: inspectorNotes || undefined,
        detections: result.detections,
        global_resnet: result.global_resnet,
        defect_pixel_ratio_percent: result.unet_segmentation.defect_pixel_ratio_percent,
        class_coverage_percent: result.unet_segmentation.class_coverage_percent,
      });
      setResult({ ...result, qc_report: updated });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed regenerating QC report');
    } finally {
      setRegenerating(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#070b12] text-slate-100">
      <HeaderBar activeTab={activeTab} onTabChange={setActiveTab} health={health} />

      <main className="mx-auto max-w-[1680px] px-4 py-5 sm:px-6">
        {error && (
          <div className="mb-4 flex items-center gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        {activeTab === 'workbench' && (
          <div className="grid gap-5 xl:grid-cols-[310px_minmax(0,1fr)_390px]">
            <InspectionWorkbench
              samples={samples}
              selectedFile={selectedFile}
              selectedSample={selectedSample}
              onSelectFile={handleSelectFile}
              onSelectSample={handleSelectSample}
              inspectionDomain={inspectionDomain}
              setInspectionDomain={setInspectionDomain}
              confThreshold={confThreshold}
              setConfThreshold={setConfThreshold}
              iouThreshold={iouThreshold}
              setIouThreshold={setIouThreshold}
              segThreshold={segThreshold}
              setSegThreshold={setSegThreshold}
              enableResnet={enableResnet}
              setEnableResnet={setEnableResnet}
              enableUnet={enableUnet}
              setEnableUnet={setEnableUnet}
              standard={standard}
              setStandard={setStandard}
              llmProvider={llmProvider}
              setLlmProvider={setLlmProvider}
              apiKey={apiKey}
              setApiKey={setApiKey}
              inspectorNotes={inspectorNotes}
              setInspectorNotes={setInspectorNotes}
              loading={loading}
              onRun={handleRunInspection}
            />

            <section className="flex flex-col gap-5">
              <MultiLayerCanvas
                result={result}
                previewUrl={previewUrl}
                selectedSample={selectedSample}
                loading={loading}
              />
              {result && <StageBreakdown result={result} />}
            </section>

            <QCReportStudio
              result={result}
              onRegenerate={handleRegenerateReport}
              regenerating={regenerating}
            />
          </div>
        )}

        {activeTab === 'analytics' && (
          <AnalyticsDashboard
            analytics={analytics}
            history={history}
            onRefresh={loadAnalyticsAndHistory}
          />
        )}

        {activeTab === 'architecture' && <ArchitectureModal health={health} />}
      </main>
    </div>
  );
}

export default App;

