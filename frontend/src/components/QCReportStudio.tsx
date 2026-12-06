import React, { useState } from 'react';
import {
  CheckCircle2,
  ClipboardCheck,
  Copy,
  Download,
  FileCheck2,
  Printer,
  RefreshCw,
  ShieldAlert,
  XCircle,
} from 'lucide-react';
import type { InspectionResponse } from '../types/qc';

interface QCReportStudioProps {
  result: InspectionResponse | null;
  onRegenerate: () => void;
  regenerating: boolean;
}

export const QCReportStudio: React.FC<QCReportStudioProps> = ({
  result,
  onRegenerate,
  regenerating,
}) => {
  const [copied, setCopied] = useState(false);

  if (!result) {
    return (
      <aside className="rounded-2xl border border-slate-800/90 bg-[#0d1422] p-5 shadow-xl">
        <div className="flex items-center gap-2 border-b border-slate-800 pb-3">
          <FileCheck2 className="h-4 w-4 text-cyan-400" />
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
            AI QC Compliance Certificate
          </h2>
        </div>
        <div className="py-16 text-center">
          <ClipboardCheck className="mx-auto mb-3 h-10 w-10 text-slate-600" />
          <p className="text-sm font-medium text-slate-300">No Inspection Run Yet</p>
          <p className="mt-1 text-xs text-slate-500">
            Run the dual-stage pipeline to generate an automated ISO/ASTM Quality Control report.
          </p>
        </div>
      </aside>
    );
  }

  const report = result.qc_report;
  const dispositionStyles =
    report.disposition === 'PASS'
      ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
      : report.disposition === 'CONDITIONAL_REVIEW'
        ? 'border-amber-500/40 bg-amber-500/15 text-amber-300'
        : 'border-rose-500/40 bg-rose-500/15 text-rose-300';

  const riskBarColor =
    report.overall_risk_score >= 65
      ? 'from-orange-500 to-rose-500'
      : report.overall_risk_score >= 30
        ? 'from-amber-400 to-orange-500'
        : 'from-emerald-400 to-cyan-400';

  const handleCopyMarkdown = async () => {
    await navigator.clipboard.writeText(report.markdown_report);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleExportJson = () => {
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${report.report_id}_${result.filename}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <aside className="flex flex-col gap-4 rounded-2xl border border-slate-800/90 bg-[#0d1422] p-5 shadow-xl">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-800/90 pb-3">
        <div>
          <div className="flex items-center gap-2">
            <FileCheck2 className="h-4 w-4 text-cyan-400" />
            <span className="font-mono text-xs font-semibold text-cyan-300">
              {report.report_id}
            </span>
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            {report.standard} &middot; {report.timestamp_utc}
          </p>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-mono text-xs font-bold tracking-wide ${dispositionStyles}`}
        >
          {report.disposition === 'PASS' ? (
            <CheckCircle2 className="h-3.5 w-3.5" />
          ) : report.disposition === 'REJECT' ? (
            <XCircle className="h-3.5 w-3.5" />
          ) : (
            <ShieldAlert className="h-3.5 w-3.5" />
          )}
          {report.disposition}
        </span>
      </div>

      {/* Risk Index Gauge */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3.5">
        <div className="mb-1.5 flex items-center justify-between text-xs">
          <span className="font-medium text-slate-300">Composite Defect Risk Score</span>
          <span className="font-mono font-bold text-white">
            {report.overall_risk_score} / 100
          </span>
        </div>
        <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
          <div
            className={`h-full rounded-full bg-gradient-to-r ${riskBarColor}`}
            style={{ width: `${Math.min(100, report.overall_risk_score)}%` }}
          />
        </div>
        <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
          <span>
            Grade: <b className="text-slate-200">{report.severity_grade}</b>
          </span>
          <span className="truncate font-mono text-[10px] text-cyan-400">
            {report.llm_provider_used}
          </span>
        </div>
      </div>

      {/* Executive Summary */}
      <div>
        <h4 className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Executive QC Summary
        </h4>
        <p className="rounded-xl border border-slate-800/80 bg-slate-900/40 p-3 text-xs leading-relaxed text-slate-200">
          {report.executive_summary}
        </p>
      </div>

      {/* Compliance Checklist */}
      <div>
        <h4 className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Standard Compliance Gates
        </h4>
        <div className="space-y-1.5">
          {report.compliance_checklist.map((c, idx) => (
            <div
              key={idx}
              className="flex items-center justify-between rounded-lg border border-slate-800/70 bg-slate-900/50 px-3 py-2 text-xs"
            >
              <div className="flex items-center gap-2">
                {c.passed ? (
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
                ) : (
                  <XCircle className="h-3.5 w-3.5 shrink-0 text-rose-400" />
                )}
                <span className="text-slate-300">{c.criterion}</span>
              </div>
              <span className="font-mono text-[11px] text-slate-400">{c.measured}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Root Cause & Corrective Actions */}
      <div>
        <h4 className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Metallurgical Root Cause
        </h4>
        <p className="text-xs leading-relaxed text-slate-300">{report.root_cause_analysis}</p>
      </div>

      <div>
        <h4 className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Corrective Shop-Floor Actions
        </h4>
        <ul className="space-y-1.5">
          {report.corrective_actions.map((act, idx) => (
            <li
              key={idx}
              className="flex items-start gap-2 rounded-lg border border-slate-800/70 bg-slate-900/40 px-2.5 py-2 text-xs text-slate-300"
            >
              <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-cyan-500/20 font-mono text-[10px] font-bold text-cyan-300">
                {idx + 1}
              </span>
              <span>{act}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Action Buttons */}
      <div className="no-print mt-auto grid grid-cols-2 gap-2 border-t border-slate-800/90 pt-3">
        <button
          type="button"
          onClick={onRegenerate}
          disabled={regenerating}
          className="flex items-center justify-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-2 text-xs font-medium text-cyan-300 transition hover:bg-cyan-500/20 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
          Regenerate LLM
        </button>
        <button
          type="button"
          onClick={handleCopyMarkdown}
          className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
        >
          <Copy className="h-3.5 w-3.5" />
          {copied ? 'Copied!' : 'Copy Markdown'}
        </button>
        <button
          type="button"
          onClick={handleExportJson}
          className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
        >
          <Download className="h-3.5 w-3.5" />
          Export JSON
        </button>
        <button
          type="button"
          onClick={() => window.print()}
          className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
        >
          <Printer className="h-3.5 w-3.5" />
          Print Certificate
        </button>
      </div>
    </aside>
  );
};

