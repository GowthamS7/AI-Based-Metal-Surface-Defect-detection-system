import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  AreaChart,
  Area,
  CartesianGrid,
} from 'recharts';
import { Activity, CheckCircle2, Clock, RefreshCw, ShieldAlert } from 'lucide-react';
import type { AnalyticsSummary, HistoryItem } from '../types/qc';

interface AnalyticsDashboardProps {
  analytics: AnalyticsSummary | null;
  history: HistoryItem[];
  onRefresh: () => void;
}

export const AnalyticsDashboard: React.FC<AnalyticsDashboardProps> = ({
  analytics,
  history,
  onRefresh,
}) => {
  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-white">QC Production Analytics &amp; Audit Log</h2>
          <p className="text-xs text-slate-400">
            Real-time telemetry persisted across dual-stage steel surface inspections.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          className="flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Metrics
        </button>
      </div>

      {/* KPI Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-800 bg-[#0d1422] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Total Inspections</span>
            <Activity className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {analytics?.total_inspections ?? 0}
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-[#0d1422] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>First-Pass Yield</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-emerald-300">
            {analytics?.pass_rate_percent ?? 0}%
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-[#0d1422] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Avg Risk Score</span>
            <ShieldAlert className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-amber-300">
            {analytics?.avg_risk_score ?? 0} / 100
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-[#0d1422] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Avg Pipeline Latency</span>
            <Clock className="h-4 w-4 text-indigo-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-indigo-300">
            {analytics?.avg_latency_ms ?? 0} ms
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-800 bg-[#0d1422] p-4">
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-300">
            Defect Class Breakdown
          </h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.defect_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="defect" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {(analytics?.defect_distribution || []).map((entry, idx) => (
                    <Cell key={idx} fill={entry.color || '#22d3ee'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0d1422] p-4">
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-300">
            Disposition Distribution
          </h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={analytics?.disposition_breakdown || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={4}
                >
                  {(analytics?.disposition_breakdown || []).map((entry, idx) => (
                    <Cell key={idx} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '12px',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0d1422] p-4">
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-300">
            Risk Score Trend (Recent Runs)
          </h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analytics?.recent_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="id" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '12px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="risk_score"
                  stroke="#22d3ee"
                  fill="#22d3ee"
                  fillOpacity={0.2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Audit History Table */}
      <div className="overflow-hidden rounded-2xl border border-slate-800 bg-[#0d1422]">
        <div className="border-b border-slate-800 px-4 py-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Inspection Audit History
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900/80 text-[11px] uppercase text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Inspection ID</th>
                <th className="px-4 py-2.5">Specimen</th>
                <th className="px-4 py-2.5">Primary Defect</th>
                <th className="px-4 py-2.5">Disposition</th>
                <th className="px-4 py-2.5">Risk Score</th>
                <th className="px-4 py-2.5">UNet Area</th>
                <th className="px-4 py-2.5">Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {history.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No inspection history recorded yet. Run an inspection in the Workbench tab.
                  </td>
                </tr>
              ) : (
                history.map((row) => (
                  <tr key={row.inspection_id} className="hover:bg-slate-900/50">
                    <td className="px-4 py-2.5 font-mono text-cyan-300">
                      {row.inspection_id}
                    </td>
                    <td className="px-4 py-2.5 text-slate-200">{row.filename}</td>
                    <td className="px-4 py-2.5 capitalize text-slate-300">
                      {row.primary_defect}
                    </td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`rounded px-2 py-0.5 font-mono text-[10px] font-semibold ${
                          row.disposition === 'PASS'
                            ? 'bg-emerald-500/15 text-emerald-300'
                            : row.disposition === 'REJECT'
                              ? 'bg-rose-500/15 text-rose-300'
                              : 'bg-amber-500/15 text-amber-300'
                        }`}
                      >
                        {row.disposition}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-200">
                      {row.risk_score}/100
                    </td>
                    <td className="px-4 py-2.5 font-mono text-pink-300">
                      {row.unet_pixel_ratio}%
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-400">
                      {row.total_ms} ms
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

