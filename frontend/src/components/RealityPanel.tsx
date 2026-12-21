import React from 'react';
import { AlertCircle, CheckCircle2, Info, Route, Sparkles } from 'lucide-react';
import type { RealityReport } from '../types/api';
import { VerdictBadge } from './Badges';

interface RealityPanelProps {
  report: RealityReport;
  onApplyReorder?: (dayNumber?: number) => void;
  optimizing?: boolean;
}

export const RealityPanel: React.FC<RealityPanelProps> = ({
  report,
  onApplyReorder,
  optimizing = false,
}) => {
  const scoreColor =
    report.score >= 80
      ? 'text-emerald-600'
      : report.score >= 55
        ? 'text-amber-600'
        : 'text-rose-600';

  const barColor =
    report.score >= 80
      ? 'bg-emerald-500'
      : report.score >= 55
        ? 'bg-amber-500'
        : 'bg-rose-500';

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Travel Reality Check
          </p>
          <div className="mt-1 flex items-baseline gap-2.5">
            <span className={`text-3xl font-bold tracking-tight ${scoreColor}`}>
              {report.score}
            </span>
            <span className="text-sm text-slate-400">/ 100</span>
            <VerdictBadge verdict={report.verdict} />
          </div>
        </div>
        <div className="text-right text-xs text-slate-500">
          <p className="font-medium text-slate-700">{report.total_distance_km.toFixed(1)} km</p>
          <p>~{report.total_travel_minutes} min local transit</p>
        </div>
      </div>

      <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${Math.max(4, report.score)}%` }}
        />
      </div>

      {report.repair_attempted && (
        <p className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700">
          <Sparkles className="h-3.5 w-3.5" />
          Auto-repair pass was attempted and re-checked honestly.
        </p>
      )}

      {onApplyReorder && report.reorder_suggestions.length > 0 && (
        <div className="mt-4 rounded-xl border border-brand-100 bg-brand-50/70 p-3.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs text-brand-700">
              <p className="font-semibold flex items-center gap-1.5">
                <Route className="h-3.5 w-3.5" />
                Route optimization available
              </p>
              <p className="mt-0.5">
                Reordering saves ~
                {report.reorder_suggestions
                  .reduce((sum, s) => sum + s.distance_saved_km, 0)
                  .toFixed(1)}{' '}
                km of backtracking.
              </p>
            </div>
            <button
              onClick={() => onApplyReorder()}
              disabled={optimizing}
              className="rounded-lg bg-brand-500 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-brand-600 disabled:opacity-60"
            >
              {optimizing ? 'Optimizing...' : 'Apply suggestion'}
            </button>
          </div>
        </div>
      )}

      <div className="mt-4 space-y-2">
        {report.issues.length === 0 ? (
          <div className="flex items-center gap-2 rounded-xl bg-emerald-50/80 px-3.5 py-2.5 text-sm text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>Realistic pacing with comfortable travel buffers between stops.</span>
          </div>
        ) : (
          report.issues.map((issue, idx) => {
            const Icon = issue.severity === 'error' ? AlertCircle : Info;
            const tone =
              issue.severity === 'error'
                ? 'border-rose-200 bg-rose-50 text-rose-800'
                : 'border-amber-200 bg-amber-50 text-amber-900';
            return (
              <div key={`${issue.code}-${idx}`} className={`rounded-xl border px-3 py-2.5 text-xs ${tone}`}>
                <div className="flex items-start gap-2">
                  <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <div>
                    <p className="font-medium">{issue.message}</p>
                    {issue.suggestion && <p className="mt-0.5 opacity-85">Tip: {issue.suggestion}</p>}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </section>
  );
};
