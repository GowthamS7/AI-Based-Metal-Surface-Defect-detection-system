import React from 'react';
import {
  Activity,
  BarChart3,
  Cpu,
  Layers,
  ShieldCheck,
  Workflow,
} from 'lucide-react';
import type { HealthResponse } from '../types/qc';

interface HeaderBarProps {
  activeTab: 'workbench' | 'analytics' | 'architecture';
  onTabChange: (tab: 'workbench' | 'analytics' | 'architecture') => void;
  health: HealthResponse | null;
}

export const HeaderBar: React.FC<HeaderBarProps> = ({
  activeTab,
  onTabChange,
  health,
}) => {
  const device = health?.provenance?.device?.toUpperCase() || 'CPU';
  const online = health?.status === 'ok';

  return (
    <header className="no-print sticky top-0 z-30 border-b border-slate-800/90 bg-[#090e17]/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1680px] flex-wrap items-center justify-between gap-4 px-5 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-500/30 bg-gradient-to-br from-cyan-500/20 to-blue-600/20 text-cyan-400 shadow-lg shadow-cyan-950/30">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold tracking-tight text-white">
                MetalGuard <span className="text-cyan-400">AI</span>
              </h1>
              <span className="rounded-full border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-mono text-[10px] font-medium text-slate-300">
                QC-PIPELINE v1.0
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Metal Defects &middot; Rust/Corrosion &middot; PCB Board &middot; Crack Vision &amp; QC
            </p>
          </div>
        </div>

        <nav className="flex items-center gap-1 rounded-xl border border-slate-800 bg-slate-900/80 p-1">
          <button
            onClick={() => onTabChange('workbench')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-xs font-medium transition ${
              activeTab === 'workbench'
                ? 'bg-cyan-500/15 text-cyan-300 shadow-inner ring-1 ring-cyan-500/30'
                : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
            }`}
          >
            <Layers className="h-3.5 w-3.5" />
            Inspection Workbench
          </button>
          <button
            onClick={() => onTabChange('analytics')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-xs font-medium transition ${
              activeTab === 'analytics'
                ? 'bg-cyan-500/15 text-cyan-300 shadow-inner ring-1 ring-cyan-500/30'
                : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
            }`}
          >
            <BarChart3 className="h-3.5 w-3.5" />
            QC Analytics &amp; Log
          </button>
          <button
            onClick={() => onTabChange('architecture')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-xs font-medium transition ${
              activeTab === 'architecture'
                ? 'bg-cyan-500/15 text-cyan-300 shadow-inner ring-1 ring-cyan-500/30'
                : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
            }`}
          >
            <Workflow className="h-3.5 w-3.5" />
            Pipeline &amp; Models
          </button>
        </nav>

        <div className="flex items-center gap-2.5">
          <div className="hidden items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900/90 px-2.5 py-1.5 font-mono text-[11px] text-slate-300 sm:flex">
            <Cpu className="h-3.5 w-3.5 text-cyan-400" />
            <span>{device}</span>
          </div>
          <div
            className={`flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
              online
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                online ? 'animate-pulse bg-emerald-400' : 'bg-amber-400'
              }`}
            />
            <Activity className="h-3.5 w-3.5" />
            <span>{online ? 'FastAPI Ready' : 'Connecting...'}</span>
          </div>
        </div>
      </div>
    </header>
  );
};

