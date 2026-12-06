import React, { useState } from 'react';
import {
  Eye,
  Flame,
  Layers,
  Maximize2,
  Scan,
  SlidersHorizontal,
  ZoomIn,
  ZoomOut,
  RotateCcw,
} from 'lucide-react';
import type { InspectionResponse, SampleItem } from '../types/qc';

type ViewMode = 'combined' | 'yolo' | 'unet_overlay' | 'heatmap' | 'split';

interface MultiLayerCanvasProps {
  result: InspectionResponse | null;
  previewUrl: string | null;
  selectedSample: SampleItem | null;
  loading: boolean;
}

export const MultiLayerCanvas: React.FC<MultiLayerCanvasProps> = ({
  result,
  previewUrl,
  selectedSample,
  loading,
}) => {
  const [viewMode, setViewMode] = useState<ViewMode>('combined');
  const [zoom, setZoom] = useState<number>(1);
  const [maskOpacity, setMaskOpacity] = useState<number>(0.75);
  const [splitPos, setSplitPos] = useState<number>(50);

  const origSrc = result
    ? `data:image/png;base64,${result.original_png_base64}`
    : previewUrl || selectedSample?.image_url || null;

  const yoloSrc = result ? `data:image/png;base64,${result.annotated_png_base64}` : null;
  const unetMaskSrc = result
    ? `data:image/png;base64,${result.unet_segmentation.mask_png_base64}`
    : null;
  const unetOverlaySrc = result
    ? `data:image/png;base64,${result.unet_segmentation.overlay_png_base64}`
    : null;
  const heatmapSrc = result
    ? `data:image/png;base64,${result.unet_segmentation.heatmap_png_base64}`
    : null;

  const tabs: { id: ViewMode; label: string; icon: React.ReactNode }[] = [
    { id: 'combined', label: 'Dual-Stage Fusion', icon: <Layers className="h-3.5 w-3.5" /> },
    { id: 'yolo', label: 'YOLOv8 Boxes', icon: <Scan className="h-3.5 w-3.5" /> },
    { id: 'unet_overlay', label: 'UNet Mask', icon: <Eye className="h-3.5 w-3.5" /> },
    { id: 'heatmap', label: 'Defect Heatmap', icon: <Flame className="h-3.5 w-3.5" /> },
    { id: 'split', label: 'Before / After Split', icon: <SlidersHorizontal className="h-3.5 w-3.5" /> },
  ];

  return (
    <div className="flex flex-col rounded-2xl border border-slate-800/90 bg-[#0d1422] shadow-xl">
      {/* Toolbar */}
      <div className="no-print flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/90 px-4 py-3">
        <div className="flex flex-wrap items-center gap-1">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              disabled={!result && t.id !== 'combined'}
              onClick={() => setViewMode(t.id)}
              className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
                viewMode === t.id
                  ? 'bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30'
                  : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-200 disabled:opacity-40'
              }`}
            >
              {t.icon}
              <span>{t.label}</span>
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          {viewMode === 'combined' && result && (
            <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1">
              <span className="text-[11px] text-slate-400">Mask Alpha</span>
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={maskOpacity}
                onChange={(e) => setMaskOpacity(parseFloat(e.target.value))}
                className="w-16 accent-cyan-400"
              />
            </div>
          )}

          <div className="flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900/80 p-0.5">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(1, +(z - 0.25).toFixed(2)))}
              className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              title="Zoom Out"
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <span className="min-w-[42px] text-center font-mono text-[11px] text-slate-300">
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(4, +(z + 0.25).toFixed(2)))}
              className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              title="Zoom In"
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setZoom(1)}
              className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              title="Reset Zoom"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Main Viewport */}
      <div className="checker-bg relative flex min-h-[380px] items-center justify-center overflow-auto p-6">
        {loading && (
          <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-slate-950/75 backdrop-blur-sm">
            <div className="h-10 w-10 animate-spin rounded-full border-2 border-cyan-400 border-t-transparent" />
            <p className="mt-3 font-mono text-xs text-cyan-300">
              Executing YOLOv8 &rarr; ResNet-50 &rarr; UNet &rarr; LLM QC...
            </p>
          </div>
        )}

        {!origSrc ? (
          <div className="text-center">
            <Maximize2 className="mx-auto mb-3 h-10 w-10 text-slate-600" />
            <p className="text-sm font-medium text-slate-300">
              Select a NEU-DET sample or upload a steel surface image
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Pretrained YOLOv8, ResNet-50, and UNet weights are ready for inference.
            </p>
          </div>
        ) : (
          <div
            className="relative inline-block overflow-hidden rounded-xl border border-slate-700/70 shadow-2xl transition-transform duration-150"
            style={{ transform: `scale(${zoom})`, transformOrigin: 'center center' }}
          >
            {viewMode === 'combined' && (
              <div className="relative">
                <img
                  src={yoloSrc || origSrc}
                  alt="Dual-Stage Surface Inspection"
                  className="max-h-[430px] w-auto select-none object-contain"
                />
                {unetMaskSrc && (
                  <img
                    src={unetMaskSrc}
                    alt="UNet Segmentation Layer"
                    style={{ opacity: maskOpacity }}
                    className="pointer-events-none absolute inset-0 h-full w-full object-contain"
                  />
                )}
              </div>
            )}

            {viewMode === 'yolo' && yoloSrc && (
              <img
                src={yoloSrc}
                alt="YOLOv8 Detections"
                className="max-h-[430px] w-auto object-contain"
              />
            )}

            {viewMode === 'unet_overlay' && unetOverlaySrc && (
              <img
                src={unetOverlaySrc}
                alt="UNet Mask Overlay"
                className="max-h-[430px] w-auto object-contain"
              />
            )}

            {viewMode === 'heatmap' && heatmapSrc && (
              <img
                src={heatmapSrc}
                alt="UNet Probability Heatmap"
                className="max-h-[430px] w-auto object-contain"
              />
            )}

            {viewMode === 'split' && result && (
              <div className="relative select-none">
                <img
                  src={origSrc}
                  alt="Original Surface"
                  className="max-h-[430px] w-auto object-contain"
                />
                <div
                  className="absolute inset-0 overflow-hidden"
                  style={{ clipPath: `inset(0 ${100 - splitPos}% 0 0)` }}
                >
                  <img
                    src={yoloSrc || origSrc}
                    alt="Annotated"
                    className="h-full w-full object-contain"
                  />
                  {unetMaskSrc && (
                    <img
                      src={unetMaskSrc}
                      alt="Mask"
                      style={{ opacity: maskOpacity }}
                      className="absolute inset-0 h-full w-full object-contain"
                    />
                  )}
                </div>
                <div
                  className="pointer-events-none absolute inset-y-0 w-0.5 bg-cyan-400 shadow-[0_0_8px_rgba(34,211,238,0.8)]"
                  style={{ left: `${splitPos}%` }}
                />
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={splitPos}
                  onChange={(e) => setSplitPos(Number(e.target.value))}
                  className="absolute inset-x-0 bottom-2 mx-auto w-11/12 cursor-ew-resize accent-cyan-400"
                />
              </div>
            )}
          </div>
        )}
      </div>

      {/* Telemetry Strip */}
      {result && (
        <div className="grid grid-cols-2 gap-2 border-t border-slate-800/90 bg-slate-950/60 px-4 py-3 sm:grid-cols-5">
          <div className="rounded-lg border border-slate-800/80 bg-slate-900/60 px-3 py-2">
            <div className="text-[10px] uppercase text-slate-400">YOLOv8 Stage</div>
            <div className="font-mono text-sm font-semibold text-cyan-300">
              {result.timings.yolo_ms} ms
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-900/60 px-3 py-2">
            <div className="text-[10px] uppercase text-slate-400">ResNet-50 Stage</div>
            <div className="font-mono text-sm font-semibold text-indigo-300">
              {result.timings.resnet_ms} ms
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-900/60 px-3 py-2">
            <div className="text-[10px] uppercase text-slate-400">UNet Seg Stage</div>
            <div className="font-mono text-sm font-semibold text-pink-300">
              {result.timings.unet_ms} ms
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-900/60 px-3 py-2">
            <div className="text-[10px] uppercase text-slate-400">Stage Consensus</div>
            <div className="font-mono text-sm font-semibold text-emerald-300">
              {result.dual_stage_agreement_rate}%
            </div>
          </div>
          <div className="rounded-lg border border-slate-800/80 bg-slate-900/60 px-3 py-2">
            <div className="text-[10px] uppercase text-slate-400">UNet Defect Area</div>
            <div className="font-mono text-sm font-semibold text-amber-300">
              {result.unet_segmentation.defect_pixel_ratio_percent}%
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

