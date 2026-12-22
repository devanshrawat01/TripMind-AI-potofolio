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
    <div className="space-y-10">
      {data.fallback_message && <ErrorBanner message={data.fallback_message} tone="warn" />}

      {/* Verified OpenStreetMap Places */}
      <section>
        <div className="mb-4 flex flex-wrap items-end justify-between gap-2 border-b editorial-rule pb-3">
          <div>
            <p className="editorial-kicker">Cartographic Directory</p>
            <h3 className="mt-1 font-serif text-3xl font-medium text-forest">
              Verified OpenStreetMap Places
            </h3>
          </div>
          <SourceBadge source="verified" />
        </div>
        {data.verified_places.length === 0 ? (
          <p className="border border-dashed border-stone/60 bg-paper px-5 py-6 text-sm italic text-stone-muted">
            No live OpenStreetMap places returned right now (status: {data.verified_places_status}).
            We never fabricate verified records.
          </p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {data.verified_places.map((p, idx) => (
              <div
                key={`${p.name}-${idx}`}
                className="flex items-start gap-4 border editorial-rule bg-paper p-5"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center border border-forest/25 bg-ivory text-forest">
                  <MapPin className="h-4 w-4" />
                </span>
                <div className="min-w-0">
                  <p className="truncate font-serif text-xl font-medium text-forest">{p.name}</p>
                  <p className="text-[11px] uppercase tracking-[0.14em] text-stone-muted">
                    {p.category} · {p.is_outdoor ? 'Outdoor' : 'Indoor'}
                  </p>
                  <div className="mt-2.5">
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
        <div className="mb-4 flex flex-wrap items-end justify-between gap-2 border-b editorial-rule pb-3">
          <div>
            <p className="editorial-kicker">Quiet Dispatches</p>
            <h3 className="mt-1 font-serif text-3xl font-medium text-forest">
              AI-Suggested Hidden Gems
            </h3>
          </div>
          <SourceBadge source="ai_suggested" />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {data.ai_hidden_gems.map((gem, idx) => (
            <div key={`${gem.name}-${idx}`} className="border editorial-rule bg-paper p-5">
              <div className="flex items-start justify-between gap-3">
                <p className="font-serif text-xl font-medium text-forest">{gem.name}</p>
                <span className="shrink-0 text-xs font-medium text-terracotta-dark">
                  {formatINR(gem.estimated_cost_inr)} est.
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slateink-light">{gem.why_special}</p>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t editorial-rule pt-3 text-[11px] text-stone-muted">
                <span>Best hour: {gem.best_time}</span>
                <SourceBadge source="ai_suggested" />
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Alternative Destinations */}
      <section>
        <div className="mb-4 border-b editorial-rule pb-3">
          <p className="editorial-kicker">Further Horizons</p>
          <h3 className="mt-1 font-serif text-3xl font-medium text-forest">
            Quieter Alternative Destinations
          </h3>
        </div>
        <div className="grid gap-4 sm:grid-cols-3">
          {data.alternative_destinations.map((alt, idx) => (
            <div key={`${alt.name}-${idx}`} className="border editorial-rule bg-paper p-5">
              <Compass className="h-4 w-4 text-terracotta" />
              <p className="mt-3 font-serif text-2xl font-medium text-forest">{alt.name}</p>
              <p className="mt-1 text-xs italic text-terracotta-dark">{alt.vibe}</p>
              <p className="mt-2 text-xs leading-relaxed text-slateink-light">{alt.why_consider}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
