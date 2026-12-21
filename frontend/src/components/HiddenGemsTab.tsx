import React from 'react';
import { Compass, MapPin } from 'lucide-react';
import type { HiddenGemsResponse } from '../types/api';
import { formatINR } from '../lib/format';
import { SourceBadge } from './Badges';
import { ErrorBanner, LoadingSkeleton } from './Feedback';

interface HiddenGemsTabProps {
  data?: HiddenGemsResponse;
  isLoading: boolean;
  error?: string | null;
}

export const HiddenGemsTab: React.FC<HiddenGemsTabProps> = ({ data, isLoading, error }) => {
  if (isLoading) return <LoadingSkeleton rows={3} />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      {data.fallback_message && <ErrorBanner message={data.fallback_message} tone="warn" />}

      {/* Verified OpenStreetMap Places */}
      <section>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-slate-900">
            Verified OpenStreetMap Places
          </h3>
          <SourceBadge source="verified" />
        </div>
        {data.verified_places.length === 0 ? (
          <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-5 text-sm text-slate-500">
            No live OpenStreetMap places returned right now (status: {data.verified_places_status}).
            We never fabricate verified places.
          </p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {data.verified_places.map((p, idx) => (
              <div
                key={`${p.name}-${idx}`}
                className="flex items-start gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-card"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                  <MapPin className="h-4 w-4" />
                </span>
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-slate-900">{p.name}</p>
                  <p className="text-xs capitalize text-slate-500">
                    {p.category} · {p.is_outdoor ? 'Outdoor' : 'Indoor'}
                  </p>
                  <div className="mt-1.5">
                    <SourceBadge source="verified" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* AI-Suggested Hidden Gems */}
      <section>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-slate-900">AI-Suggested Hidden Gems</h3>
          <SourceBadge source="ai_suggested" />
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {data.ai_hidden_gems.map((gem, idx) => (
            <div
              key={`${gem.name}-${idx}`}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card"
            >
              <div className="flex items-start justify-between gap-2">
                <p className="text-sm font-semibold text-slate-900">{gem.name}</p>
                <span className="text-xs font-medium text-slate-500">
                  {formatINR(gem.estimated_cost_inr)} est.
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">{gem.why_special}</p>
              <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <span>Best time: {gem.best_time}</span>
                <SourceBadge source="ai_suggested" />
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Alternative Destinations */}
      <section>
        <h3 className="mb-3 text-base font-semibold text-slate-900">
          Quieter Alternative Destinations
        </h3>
        <div className="grid gap-3 sm:grid-cols-3">
          {data.alternative_destinations.map((alt, idx) => (
            <div
              key={`${alt.name}-${idx}`}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card"
            >
              <Compass className="h-5 w-5 text-brand-600" />
              <p className="mt-2 text-sm font-semibold text-slate-900">{alt.name}</p>
              <p className="mt-0.5 text-xs font-medium text-brand-700">{alt.vibe}</p>
              <p className="mt-1.5 text-xs text-slate-500">{alt.why_consider}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
