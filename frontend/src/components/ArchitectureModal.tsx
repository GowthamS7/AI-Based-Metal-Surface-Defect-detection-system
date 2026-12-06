import React from 'react';
import { ArrowRight, Box, Cpu, FileText, Flame, Layers, Server, Zap } from 'lucide-react';
import type { HealthResponse } from '../types/qc';

interface ArchitectureModalProps {
  health: HealthResponse | null;
}

export const ArchitectureModal: React.FC<ArchitectureModalProps> = ({ health }) => {
  const p = health?.provenance || {};

  const stages = [
    {
      stage: 'Metal Domain — Stage 1',
      title: 'YOLOv8s (NEU-DET Steel)',
      icon: <Box className="h-5 w-5 text-cyan-400" />,
      source: p.stage1_yolov8 || 'Aarun-1/defect-detector-neu-det',
      desc: 'Detects crazing, inclusion, patches, pitted_surface, rolled-in_scale, and scratches on steel surfaces.',
      endpoint: 'POST /api/v1/detect',
    },
    {
      stage: 'Metal Domain — Stage 2A',
      title: 'ResNet-50 Verification',
      icon: <Cpu className="h-5 w-5 text-indigo-400" />,
      source: p.stage2_resnet50 || 'mdsajjadullah/steel-surface-defect-detection-resnet50',
      desc: 'Verifies each cropped metal ROI and global surface frame to compute dual-stage consensus.',
      endpoint: 'POST /api/v1/classify',
    },
    {
      stage: 'Metal Domain — Stage 2B',
      title: 'UNet (ResNet-50 Backbone)',
      icon: <Layers className="h-5 w-5 text-pink-400" />,
      source: p.stage2_unet || 'pavan-yadav-sde/surface-defect-segmentation',
      desc: 'Generates pixel-level segmentation masks, probability heatmaps, and defect coverage %.',
      endpoint: 'POST /api/v1/segment',
    },
    {
      stage: 'Rust & Corrosion Specialist',
      title: 'YOLO11-Seg Corrosion',
      icon: <Flame className="h-5 w-5 text-orange-400" />,
      source: p.rust_yolo11_seg || 'Decizez/yolov-corrosion-detection',
      desc: 'Detects and instance-segments iron rust, copper corrosion, mild/moderate/severe corrosion.',
      endpoint: 'inspection_domain=rust | metal_rust',
    },
    {
      stage: 'PCB Board Specialists',
      title: 'YOLOv8 Bare + PCBA-Seg',
      icon: <Cpu className="h-5 w-5 text-purple-400" />,
      source: `${p.pcb_bare_yolov8 || 'Tanishjain9/pcb-defect-detection-yolov8'} + ${p.pcb_seg_yolov8m || 'keremberke/yolov8m-pcb-defect-segmentation'}`,
      desc: 'Detects missing_hole, mouse_bite, open_circuit, short, spur, spurious_copper, dry_joint, PCB_damage.',
      endpoint: 'inspection_domain=pcb',
    },
    {
      stage: 'Crack Specialist',
      title: 'YOLOv8-Crack-Seg',
      icon: <Zap className="h-5 w-5 text-rose-400" />,
      source: p.crack_yolov8_seg || 'OpenSistemas/YOLOv8-crack-seg',
      desc: 'Performs bounding-box localization and pixel-level instance segmentation of surface & structural cracks.',
      endpoint: 'inspection_domain=crack',
    },
    {
      stage: 'Stage 3 — Compliance Synthesis',
      title: 'LLM QC Compliance Engine',
      icon: <FileText className="h-5 w-5 text-amber-400" />,
      source: 'Gemini / OpenAI / Groq / Ollama + Expert Fallback',
      desc: 'Generates ISO 8785, ISO 8501-1, IPC-A-610/IPC-600, and ACI 224R/ASTM E165 compliance reports.',
      endpoint: 'POST /api/v1/qc-report',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-white">
          Multi-Domain Vision Pipeline &amp; Pretrained Model Provenance
        </h2>
        <p className="text-xs text-slate-400">
          Zero-training industrial inspection combining 7 pretrained Hugging Face vision models and FastAPI microservices.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {stages.map((s, idx) => (
          <div
            key={s.stage}
            className="relative flex flex-col justify-between rounded-2xl border border-slate-800 bg-[#0d1422] p-5 shadow-xl"
          >
            <div>
              <div className="mb-3 flex items-center justify-between">
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-2.5">
                  {s.icon}
                </div>
                {idx < stages.length - 1 && (
                  <ArrowRight className="hidden h-4 w-4 text-slate-600 xl:block" />
                )}
              </div>
              <div className="font-mono text-[10px] uppercase tracking-wider text-cyan-400">
                {s.stage}
              </div>
              <h3 className="mt-1 text-sm font-bold text-white">{s.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-slate-400">{s.desc}</p>
            </div>

            <div className="mt-4 space-y-2 border-t border-slate-800/80 pt-3">
              <div className="truncate font-mono text-[10px] text-slate-300" title={s.source}>
                Weights: {s.source}
              </div>
              <div className="inline-flex items-center gap-1.5 rounded bg-slate-900 px-2 py-1 font-mono text-[10px] text-emerald-300">
                <Server className="h-3 w-3" />
                {s.endpoint}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
