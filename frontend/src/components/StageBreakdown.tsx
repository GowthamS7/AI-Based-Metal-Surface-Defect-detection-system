import React from 'react';
import { Check, Cpu, AlertTriangle, Grid } from 'lucide-react';
import type { InspectionResponse } from '../types/qc';

interface StageBreakdownProps {
  result: InspectionResponse;
}

export const StageBreakdown: React.FC<StageBreakdownProps> = ({ result }) => {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {/* ROI Dual-Stage Verification */}
      <div className="rounded-2xl border border-slate-800/90 bg-[#0d1422] p-4 shadow-xl">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Cpu className="h-4 w-4 text-cyan-400" />
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
              Stage 1 &rarr; 2A: YOLOv8 + ResNet-50 Verification
            </h3>
          </div>
          <span className="rounded-md bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-slate-300">
            {result.detections.length} ROI(s)
          </span>
        </div>

        {result.detections.length === 0 ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-xs text-slate-400">
            No localized bounding-box detections above threshold. Global ResNet-50 predicts{' '}
            <span className="font-semibold text-cyan-300">
              {result.global_resnet.predicted_class}
            </span>{' '}
            ({(result.global_resnet.confidence * 100).toFixed(1)}%).
          </div>
        ) : (
          <div className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
            {result.detections.map((d) => (
              <div
                key={d.id}
                className="flex items-center gap-3 rounded-xl border border-slate-800/90 bg-slate-900/60 p-2.5"
              >
                {d.crop_base64 ? (
                  <img
                    src={`data:image/png;base64,${d.crop_base64}`}
                    alt={d.final_class}
                    className="h-14 w-14 shrink-0 rounded-lg border border-slate-700 object-cover"
                  />
                ) : (
                  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-lg border border-slate-700 bg-slate-800 font-mono text-xs text-slate-400">
                    #{d.id}
                  </div>
                )}

                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: d.color }}
                      />
                      <span className="truncate text-xs font-semibold text-white">
                        #{d.id} {d.final_class}
                      </span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
                        {d.iso_code}
                      </span>
                    </div>
                    <span className="font-mono text-xs font-semibold text-cyan-300">
                      {(d.final_confidence * 100).toFixed(1)}%
                    </span>
                  </div>

                  <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-400">
                    <span className="rounded bg-cyan-500/10 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                      {d.detector_source}
                    </span>
                    <span>
                      Det: <b className="text-slate-200">{d.yolo_class}</b> (
                      {(d.yolo_confidence * 100).toFixed(0)}%)
                    </span>
                    {d.detector_source === 'YOLOv8-Metal' && (
                      <span>
                        ResNet: <b className="text-slate-200">{d.resnet_class}</b> (
                        {(d.resnet_confidence * 100).toFixed(0)}%)
                      </span>
                    )}
                    <span>Area: {d.area_percent}%</span>
                    {d.consensus ? (
                      <span className="inline-flex items-center gap-1 text-emerald-400">
                        <Check className="h-3 w-3" /> Verified
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-amber-400">
                        <AlertTriangle className="h-3 w-3" /> Diverged
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Stage 2A Global ResNet + Stage 2B UNet Coverage */}
      <div className="rounded-2xl border border-slate-800/90 bg-[#0d1422] p-4 shadow-xl">
        <div className="mb-3 flex items-center gap-2">
          <Grid className="h-4 w-4 text-pink-400" />
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
            Stage 2A &amp; 2B: ResNet-50 Top-K &amp; UNet Pixel Coverage
          </h3>
        </div>

        <div className="space-y-4">
          <div>
            <div className="mb-2 text-[11px] font-medium text-slate-400">
              Global ResNet-50 Softmax Distribution
            </div>
            <div className="space-y-1.5">
              {result.global_resnet.top_k.map((item) => (
                <div key={item.class} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-300">{item.display_name}</span>
                    <span className="font-mono text-slate-300">
                      {(item.confidence * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-cyan-400"
                      style={{ width: `${Math.min(100, item.confidence * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="border-t border-slate-800/80 pt-3">
            <div className="mb-2 flex items-center justify-between text-[11px] font-medium text-slate-400">
              <span>UNet ResNet-18 Pixel Segmentation Classes</span>
              <span className="font-mono text-pink-300">
                Peak Prob: {(result.unet_segmentation.max_probability * 100).toFixed(1)}%
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {Object.entries(result.unet_segmentation.class_coverage_percent).map(
                ([cls, pct]) => (
                  <div
                    key={cls}
                    className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-900/60 px-2.5 py-1.5 text-xs"
                  >
                    <span className="capitalize text-slate-300">{cls}</span>
                    <span className="font-mono font-semibold text-pink-300">{pct}%</span>
                  </div>
                )
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

