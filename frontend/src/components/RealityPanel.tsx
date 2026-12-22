import React from 'react';
import { AlertCircle, Check, Info, Route, Sparkles } from 'lucide-react';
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
      ? 'text-forest'
      : report.score >= 55
        ? 'text-terracotta-dark'
        : 'text-[#8A3B2B]';

  const barColor =
    report.score >= 80
      ? 'bg-forest'
      : report.score >= 55
        ? 'bg-terracotta'
        : 'bg-[#8A3B2B]';

  return (
    <section className="border editorial-rule bg-paper p-6">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b editorial-rule pb-4">
        <div>
          <p className="editorial-kicker">Travel Reality Check</p>
          <div className="mt-2 flex items-baseline gap-3">
            <span className={`font-serif text-5xl font-medium leading-none ${scoreColor}`}>
              {report.score}
            </span>
            <span className="font-serif text-xl italic text-stone-muted">/ 100</span>
            <VerdictBadge verdict={report.verdict} />
          </div>
        </div>
        <div className="text-right text-[11px] uppercase tracking-[0.14em] text-stone-muted">
          <p className="font-semibold text-forest">{report.total_distance_km.toFixed(1)} km</p>
          <p className="mt-0.5">~{report.total_travel_minutes} min local</p>
        </div>
      </div>

      <div className="mt-4 h-[2px] w-full bg-stone/30">
        <div
          className={`h-full transition-all duration-500 ${barColor}`}
          style={{ width: `${Math.max(4, report.score)}%` }}
        />
      </div>

      {report.repair_attempted && (
        <p className="mt-4 inline-flex items-center gap-1.5 border border-stone/50 bg-ivory px-3 py-1 text-[11px] text-slateink">
          <Sparkles className="h-3 w-3 text-terracotta" />
          Auto-repair pass was attempted and re-checked honestly.
        </p>
      )}

      {onApplyReorder && report.reorder_suggestions.length > 0 && (
        <div className="mt-4 border-l-2 border-terracotta bg-ivory p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="text-xs text-forest">
              <p className="flex items-center gap-1.5 font-semibold uppercase tracking-[0.14em]">
                <Route className="h-3.5 w-3.5 text-terracotta" />
                Route optimization available
              </p>
              <p className="mt-1 text-slateink-light">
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
              className="bg-forest px-3.5 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-ivory transition hover:bg-terracotta disabled:opacity-60"
            >
              {optimizing ? 'Optimizing...' : 'Apply suggestion'}
            </button>
          </div>
        </div>
      )}

      <div className="mt-4 space-y-2.5">
        {report.issues.length === 0 ? (
          <div className="flex items-start gap-2.5 border border-forest/25 bg-forest/5 px-3.5 py-3 text-xs text-forest">
            <Check className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>Realistic pacing with comfortable breathing room between stops.</span>
          </div>
        ) : (
          report.issues.map((issue, idx) => {
            const Icon = issue.severity === 'error' ? AlertCircle : Info;
            const tone =
              issue.severity === 'error'
                ? 'border-[#8A3B2B]/40 bg-[#8A3B2B]/5 text-[#6E2D20]'
                : 'border-terracotta/40 bg-terracotta/5 text-forest';
            return (
              <div key={`${issue.code}-${idx}`} className={`border px-3.5 py-2.5 text-xs ${tone}`}>
                <div className="flex items-start gap-2">
                  <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-terracotta-dark" />
                  <div>
                    <p className="font-medium leading-relaxed">{issue.message}</p>
                    {issue.suggestion && (
                      <p className="mt-0.5 text-[11px] opacity-80">Note: {issue.suggestion}</p>
                    )}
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
