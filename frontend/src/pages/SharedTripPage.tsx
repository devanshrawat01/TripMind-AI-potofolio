import React from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api } from '../lib/api';
import { destinationGradient, formatINR } from '../lib/format';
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
    <div className="mx-auto max-w-4xl space-y-6">
      <div
        className={`rounded-3xl bg-gradient-to-br ${destinationGradient(
          trip.destination
        )} p-6 text-white shadow-card sm:p-8`}
      >
        <span className="rounded-full bg-white/20 px-2.5 py-0.5 text-xs font-medium">
          Read-only shared trip
        </span>
        <h1 className="mt-3 text-3xl font-bold tracking-tight">{trip.title}</h1>
        <p className="mt-1 text-sm opacity-90">
          {trip.destination} · {trip.start_date} to {trip.end_date} · {trip.travelers} traveler(s)
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-slate-800">
            Reality Score: {trip.reality_report_json.score}/100
          </span>
          <VerdictBadge verdict={trip.reality_report_json.verdict} />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm font-bold text-slate-900">
            {formatINR(trip.budget_report_json.total_estimated_inr)}
          </span>
          <EstimateBadge label="estimate" />
        </div>
      </div>

      {trip.itinerary_json.days.map((day) => (
        <section key={day.day_number} className="space-y-3">
          <h2 className="text-lg font-bold text-slate-900">
            Day {day.day_number}: {day.theme} ({day.date})
          </h2>
          {day.activities.map((a) => (
            <div
              key={a.id}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-xs font-medium text-brand-700">
                    {a.start_time} – {a.end_time}
                  </p>
                  <p className="text-sm font-semibold text-slate-900">{a.name}</p>
                </div>
                <div className="flex items-center gap-2">
                  <SourceBadge source={a.source} />
                  <span className="text-xs font-medium text-slate-600">
                    {formatINR(a.estimated_cost_inr)} (est.)
                  </span>
                </div>
              </div>
              {a.description && <p className="mt-1.5 text-xs text-slate-600">{a.description}</p>}
            </div>
          ))}
        </section>
      ))}
    </div>
  );
};
