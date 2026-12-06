import React, { useRef, useState } from 'react';
import {
  CheckCircle2,
  Cpu,
  Database,
  Flame,
  Layers,
  Loader2,
  Play,
  Shield,
  Sliders,
  Sparkles,
  UploadCloud,
  Zap,
} from 'lucide-react';
import type { InspectionDomain, SampleItem } from '../types/qc';

interface InspectionWorkbenchProps {
  samples: SampleItem[];
  selectedFile: File | null;
  selectedSample: SampleItem | null;
  onSelectFile: (file: File) => void;
  onSelectSample: (sample: SampleItem) => void;
  inspectionDomain: InspectionDomain;
  setInspectionDomain: (d: InspectionDomain) => void;
  confThreshold: number;
  setConfThreshold: (v: number) => void;
  iouThreshold: number;
  setIouThreshold: (v: number) => void;
  segThreshold: number;
  setSegThreshold: (v: number) => void;
  enableResnet: boolean;
  setEnableResnet: (v: boolean) => void;
  enableUnet: boolean;
  setEnableUnet: (v: boolean) => void;
  standard: string;
  setStandard: (v: string) => void;
  llmProvider: string;
  setLlmProvider: (v: string) => void;
  apiKey: string;
  setApiKey: (v: string) => void;
  inspectorNotes: string;
  setInspectorNotes: (v: string) => void;
  loading: boolean;
  onRun: () => void;
}

const DOMAIN_OPTIONS: { id: InspectionDomain; label: string; icon: React.ReactNode }[] = [
  { id: 'metal_rust', label: 'Metal + Rust', icon: <Shield className="h-3 w-3" /> },
  { id: 'rust', label: 'Rust Only', icon: <Flame className="h-3 w-3" /> },
  { id: 'pcb', label: 'PCB Board', icon: <Cpu className="h-3 w-3" /> },
  { id: 'crack', label: 'Cracks', icon: <Zap className="h-3 w-3" /> },
  { id: 'all', label: 'All Surfaces', icon: <Layers className="h-3 w-3" /> },
];

export const InspectionWorkbench: React.FC<InspectionWorkbenchProps> = ({
  samples,
  selectedFile,
  selectedSample,
  onSelectFile,
  onSelectSample,
  inspectionDomain,
  setInspectionDomain,
  confThreshold,
  setConfThreshold,
  iouThreshold,
  setIouThreshold,
  segThreshold,
  setSegThreshold,
  enableResnet,
  setEnableResnet,
  enableUnet,
  setEnableUnet,
  standard,
  setStandard,
  llmProvider,
  setLlmProvider,
  apiKey,
  setApiKey,
  inspectorNotes,
  setInspectorNotes,
  loading,
  onRun,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [sampleFilter, setSampleFilter] = useState<string>('all');

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files?.[0];
    if (f && f.type.startsWith('image/')) {
      onSelectFile(f);
    }
  };

  const filteredSamples =
    sampleFilter === 'all' ? samples : samples.filter((s) => s.domain === sampleFilter);

  return (
    <aside className="no-print flex flex-col gap-4">
      {/* Domain Mode Selector */}
      <div className="rounded-2xl border border-slate-800/90 bg-[#0d1422] p-4 shadow-xl">
        <div className="mb-2.5 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Inspection Domain
          </span>
          <span className="font-mono text-[10px] text-cyan-400">MULTI-MODEL</span>
        </div>
        <div className="grid grid-cols-2 gap-1.5">
          {DOMAIN_OPTIONS.map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => setInspectionDomain(opt.id)}
              className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-2 text-xs font-medium transition ${
                inspectionDomain === opt.id
                  ? 'border-cyan-400/50 bg-cyan-500/15 text-cyan-300 shadow-inner'
                  : 'border-slate-800 bg-slate-900/60 text-slate-400 hover:border-slate-700 hover:text-slate-200'
              } ${opt.id === 'all' ? 'col-span-2 justify-center' : ''}`}
            >
              {opt.icon}
              <span>{opt.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Upload Specimen Card */}
      <div className="rounded-2xl border border-slate-800/90 bg-[#0d1422] p-4 shadow-xl">
        <div className="mb-3 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            1. Surface Specimen Input
          </span>
          <span className="font-mono text-[10px] text-cyan-400">METAL / PCB / CRACK</span>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          className={`cursor-pointer rounded-xl border-2 border-dashed p-4 text-center transition ${
            dragging
              ? 'border-cyan-400 bg-cyan-500/10'
              : 'border-slate-700/80 bg-slate-900/50 hover:border-cyan-500/50 hover:bg-slate-900'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) onSelectFile(f);
            }}
          />
          <UploadCloud className="mx-auto mb-2 h-7 w-7 text-cyan-400" />
          <p className="text-xs font-medium text-slate-200">
            Drop metal, rust, PCB, or crack image
          </p>
          <p className="mt-1 text-[11px] text-slate-500">JPG, PNG, BMP supported</p>
          {selectedFile && (
            <div className="mt-2 inline-flex items-center gap-1.5 rounded-md bg-cyan-500/15 px-2.5 py-1 text-[11px] font-medium text-cyan-300">
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span className="max-w-[190px] truncate">{selectedFile.name}</span>
            </div>
          )}
        </div>

        {/* Multi-Domain Pretrained Dataset Samples */}
        <div className="mt-4">
          <div className="mb-2 flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              <Database className="h-3.5 w-3.5 text-cyan-400" />
              Dataset Samples
            </span>
            <span className="font-mono text-[10px] text-slate-500">
              {filteredSamples.length} ready
            </span>
          </div>

          <div className="mb-2 flex flex-wrap gap-1">
            {[
              ['all', 'All'],
              ['metal', 'Metal'],
              ['rust', 'Rust'],
              ['pcb', 'PCB'],
              ['crack', 'Crack'],
            ].map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setSampleFilter(key)}
                className={`rounded-md px-2 py-0.5 text-[10px] font-medium transition ${
                  sampleFilter === key
                    ? 'bg-cyan-500/20 text-cyan-300 ring-1 ring-cyan-500/30'
                    : 'bg-slate-900 text-slate-400 hover:text-slate-200'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {filteredSamples.length === 0 ? (
            <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-3 text-center text-xs text-slate-500">
              Loading samples from Hugging Face...
            </div>
          ) : (
            <div className="grid max-h-48 grid-cols-3 gap-2 overflow-y-auto pr-1">
              {filteredSamples.map((s) => {
                const isSelected = !selectedFile && selectedSample?.id === s.id;
                return (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => onSelectSample(s)}
                    className={`group relative overflow-hidden rounded-lg border text-left transition ${
                      isSelected
                        ? 'border-cyan-400 ring-2 ring-cyan-400/30'
                        : 'border-slate-800 hover:border-slate-600'
                    }`}
                    title={`${s.display_name} [${s.domain.toUpperCase()}] (${s.filename})`}
                  >
                    <img
                      src={s.image_url}
                      alt={s.display_name}
                      className="h-14 w-full object-cover transition group-hover:scale-105"
                    />
                    <span className="absolute right-1 top-1 rounded bg-slate-950/85 px-1 py-0.5 font-mono text-[8px] uppercase text-cyan-300">
                      {s.domain}
                    </span>
                    <div className="truncate bg-slate-950/90 px-1.5 py-1 font-mono text-[9px] font-medium text-slate-300">
                      {s.display_name}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Vision Pipeline Hyperparameters */}
      <div className="rounded-2xl border border-slate-800/90 bg-[#0d1422] p-4 shadow-xl">
        <div className="mb-3 flex items-center gap-2">
          <Sliders className="h-3.5 w-3.5 text-cyan-400" />
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            2. Vision Pipeline Controls
          </span>
        </div>

        <div className="space-y-3">
          <div>
            <div className="mb-1 flex justify-between text-xs">
              <span className="text-slate-400">Detection Confidence</span>
              <span className="font-mono text-cyan-300">{confThreshold.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min={0.05}
              max={0.85}
              step={0.05}
              value={confThreshold}
              onChange={(e) => setConfThreshold(parseFloat(e.target.value))}
              className="w-full accent-cyan-400"
            />
          </div>

          <div>
            <div className="mb-1 flex justify-between text-xs">
              <span className="text-slate-400">NMS IoU Threshold</span>
              <span className="font-mono text-cyan-300">{iouThreshold.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min={0.1}
              max={0.85}
              step={0.05}
              value={iouThreshold}
              onChange={(e) => setIouThreshold(parseFloat(e.target.value))}
              className="w-full accent-cyan-400"
            />
          </div>

          <div>
            <div className="mb-1 flex justify-between text-xs">
              <span className="text-slate-400">Mask Sensitivity</span>
              <span className="font-mono text-cyan-300">{segThreshold.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min={0.15}
              max={0.85}
              step={0.05}
              value={segThreshold}
              onChange={(e) => setSegThreshold(parseFloat(e.target.value))}
              className="w-full accent-cyan-400"
            />
          </div>

          <div className="grid grid-cols-2 gap-2 pt-1">
            <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={enableResnet}
                onChange={(e) => setEnableResnet(e.target.checked)}
                className="rounded accent-cyan-400"
              />
              <span>ResNet-50</span>
            </label>
            <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={enableUnet}
                onChange={(e) => setEnableUnet(e.target.checked)}
                className="rounded accent-cyan-400"
              />
              <span>Seg Mask</span>
            </label>
          </div>
        </div>
      </div>

      {/* LLM Compliance Module Config */}
      <div className="rounded-2xl border border-slate-800/90 bg-[#0d1422] p-4 shadow-xl">
        <div className="mb-3 flex items-center gap-2">
          <Sparkles className="h-3.5 w-3.5 text-amber-400" />
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            3. LLM QC Compliance Engine
          </span>
        </div>

        <div className="space-y-2.5">
          <div>
            <label className="mb-1 block text-[11px] text-slate-400">Compliance Standard</label>
            <select
              value={standard}
              onChange={(e) => setStandard(e.target.value)}
              className="w-full rounded-lg border border-slate-700/80 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
            >
              <option value="auto">Auto (Match Inspection Domain)</option>
              <option value="ISO 8785 / ISO 8501-1 (Metal & Corrosion)">
                ISO 8785 / ISO 8501-1 (Metal &amp; Rust)
              </option>
              <option value="IPC-A-610 / IPC-600 Class 2 (PCB Inspection)">
                IPC-A-610 / IPC-600 (PCB Board)
              </option>
              <option value="ACI 224R / ASTM E165 (Crack Compliance)">
                ACI 224R / ASTM E165 (Crack NDT)
              </option>
              <option value="EN 10163-2 Class B">EN 10163-2 Class B (Hot-Rolled Plate)</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-[11px] text-slate-400">LLM Summary Provider</label>
            <select
              value={llmProvider}
              onChange={(e) => setLlmProvider(e.target.value)}
              className="w-full rounded-lg border border-slate-700/80 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
            >
              <option value="auto">Auto (Env Key or Expert Engine)</option>
              <option value="expert">Industrial QC Expert Engine (Offline)</option>
              <option value="gemini">Google Gemini 2.0 Flash</option>
              <option value="openai">OpenAI GPT-4o-mini</option>
              <option value="groq">Groq Llama 3.3 70B</option>
              <option value="ollama">Ollama Local (llama3.2)</option>
            </select>
          </div>

          {['gemini', 'openai', 'groq'].includes(llmProvider) && (
            <div>
              <label className="mb-1 block text-[11px] text-slate-400">
                API Key (optional if set in .env)
              </label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Paste provider API key..."
                className="w-full rounded-lg border border-slate-700/80 bg-slate-900 px-2.5 py-1.5 font-mono text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
              />
            </div>
          )}

          <div>
            <label className="mb-1 block text-[11px] text-slate-400">
              Line / Lot Operator Notes (optional)
            </label>
            <input
              type="text"
              value={inspectorNotes}
              onChange={(e) => setInspectorNotes(e.target.value)}
              placeholder="e.g., Line #3, Batch B-204"
              className="w-full rounded-lg border border-slate-700/80 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
            />
          </div>
        </div>

        <button
          type="button"
          onClick={onRun}
          disabled={loading || (!selectedFile && !selectedSample)}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-4 py-2.5 text-xs font-semibold text-white shadow-lg shadow-cyan-950/50 transition hover:from-cyan-400 hover:to-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Running Multi-Stage Pipeline...
            </>
          ) : (
            <>
              <Play className="h-4 w-4 fill-current" />
              Run QC Inspection
            </>
          )}
        </button>
      </div>
    </aside>
  );
};
