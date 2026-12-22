import React from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api } from '../lib/api';
import { destinationCoordinatesCaption, destinationPhoto, formatINR } from '../lib/format';
import { EstimateBadge, SourceBadge, VerdictBadge } from '../components/Badges';
import { ErrorBanner, LoadingSkeleton } from '../components/Feedback';

export const SharedTripPage: React.FC = () => {
  const { token } = useParams();
  const query = useQuery({
    queryKey: ['shared-trip', token],
    queryFn: () => api.getSharedTrip(token || ''),
    enabled: Boolean(token),
  });

  if (query.isLoading) return <LoadingSkeleton rows={3} />;
  if (query.error || !query.data) {
    return (
      <ErrorBanner
        message={query.error instanceof Error ? query.error.message : 'Shared trip not found.'}
      />
    );
  }

  const trip = query.data;
  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <div className="relative overflow-hidden border border-stone/50 bg-forest text-ivory shadow-editorial">
        <img
          src={destinationPhoto(trip.destination)}
          alt={trip.destination}
          className="h-72 w-full object-cover opacity-75"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-forest/95 via-forest/40 to-transparent" />
        <div className="absolute inset-x-0 bottom-0 p-8">
          <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-terracotta-light">
            Read-Only Dispatch · {destinationCoordinatesCaption(trip.destination)}
          </p>
          <h1 className="mt-2 font-serif text-4xl font-normal sm:text-5xl">{trip.title}</h1>
          <p className="mt-2 text-xs uppercase tracking-[0.14em] text-ivory/80">
            {trip.destination} · {trip.start_date} – {trip.end_date} · {trip.travelers} traveller(s)
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4 border-y editorial-rule bg-paper px-6 py-4">
        <div className="flex items-center gap-3">
          <span className="font-serif text-2xl text-forest">
            Score {trip.reality_report_json.score} / 100
          </span>
          <VerdictBadge verdict={trip.reality_report_json.verdict} />
        </div>
        <div className="flex items-center gap-2.5">
          <span className="font-serif text-2xl text-forest">
            {formatINR(trip.budget_report_json.total_estimated_inr)}
          </span>
          <EstimateBadge label="estimate" />
        </div>
      </div>

      {trip.itinerary_json.days.map((day) => (
        <section key={day.day_number} className="space-y-4">
          <div className="border-b editorial-rule pb-2">
            <p className="editorial-kicker text-terracotta">
              Day {String(day.day_number).padStart(2, '0')} · {day.date}
            </p>
            <h2 className="mt-0.5 font-serif text-3xl text-forest">{day.theme}</h2>
          </div>

          <div className="space-y-3">
            {day.activities.map((a) => (
              <div key={a.id} className="border editorial-rule bg-paper p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-terracotta-dark">
                      {a.start_time} – {a.end_time}
                    </p>
                    <p className="mt-1 font-serif text-2xl font-medium text-forest">{a.name}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <SourceBadge source={a.source} />
                    <span className="text-xs font-medium text-slateink-light">
                      {formatINR(a.estimated_cost_inr)} (est.)
                    </span>
                  </div>
                </div>
                {a.description && (
                  <p className="mt-2 text-sm leading-relaxed text-slateink-light">
                    {a.description}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
};
