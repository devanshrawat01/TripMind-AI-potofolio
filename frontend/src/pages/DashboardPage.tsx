import React from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Calendar, Copy, Plus, Trash2, Users } from 'lucide-react';
import { api } from '../lib/api';
import { destinationGradient, formatINR, formatShortDate } from '../lib/format';
import { EstimateBadge, VerdictBadge } from '../components/Badges';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/Feedback';

export const DashboardPage: React.FC = () => {
  const qc = useQueryClient();

  const { data, isLoading, error } = useQuery({
    queryKey: ['trips'],
    queryFn: () => api.listTrips(1, 30),
  });

  const duplicateMutation = useMutation({
    mutationFn: (id: number) => api.duplicateTrip(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['trips'] }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteTrip(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['trips'] }),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Your Trips
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Open an itinerary to inspect the route map, reality score, weather, and companion chat.
          </p>
        </div>
        <Link
          to="/trips/new"
          className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-600"
        >
          <Plus className="h-4 w-4" />
          New Trip
        </Link>
      </div>

      {isLoading && <LoadingSkeleton rows={3} />}
      {error && (
        <ErrorBanner message={error instanceof Error ? error.message : 'Failed to load trips.'} />
      )}
      {duplicateMutation.error && (
        <ErrorBanner
          message={
            duplicateMutation.error instanceof Error
              ? duplicateMutation.error.message
              : 'Failed to duplicate trip.'
          }
        />
      )}
      {deleteMutation.error && (
        <ErrorBanner
          message={
            deleteMutation.error instanceof Error
              ? deleteMutation.error.message
              : 'Failed to delete trip.'
          }
        />
      )}

      {data && data.items.length === 0 && (
        <EmptyState
          title="No trips planned yet"
          description="Create your first itinerary to get a reality-checked schedule, interactive map, and INR budget breakdown."
          action={
            <Link
              to="/trips/new"
              className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-600"
            >
              <Plus className="h-4 w-4" />
              Plan your first trip
            </Link>
          }
        />
      )}

      {data && data.items.length > 0 && (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {data.items.map((trip) => (
            <article
              key={trip.id}
              className="group flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card transition hover:-translate-y-0.5"
            >
              <Link to={`/trips/${trip.id}`} className="block">
                <div
                  className={`bg-gradient-to-br ${destinationGradient(
                    trip.destination
                  )} px-5 py-5 text-white`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-medium uppercase tracking-wider opacity-90">
                      {trip.destination}
                    </span>
                    <span className="rounded-full bg-white/20 px-2.5 py-0.5 text-xs font-semibold">
                      Score {trip.score}
                    </span>
                  </div>
                  <h2 className="mt-3 line-clamp-1 text-lg font-bold tracking-tight">
                    {trip.title}
                  </h2>
                </div>
              </Link>

              <div className="flex flex-1 flex-col justify-between p-4">
                <div className="space-y-2.5 text-xs text-slate-600">
                  <div className="flex items-center gap-2">
                    <Calendar className="h-3.5 w-3.5 text-slate-400" />
                    <span>
                      {formatShortDate(trip.start_date)} – {formatShortDate(trip.end_date)}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5">
                      <Users className="h-3.5 w-3.5 text-slate-400" />
                      {trip.travelers} traveler(s)
                    </span>
                    <VerdictBadge verdict={trip.verdict} />
                  </div>
                  <div className="flex items-center justify-between border-t border-slate-100 pt-2.5">
                    <span className="font-semibold text-slate-900">
                      {formatINR(trip.total_estimated_inr)}
                    </span>
                    <EstimateBadge label="estimate" />
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <Link
                    to={`/trips/${trip.id}`}
                    className="text-xs font-semibold text-brand-700 hover:underline"
                  >
                    Open itinerary →
                  </Link>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      title="Duplicate trip"
                      aria-label={`Duplicate ${trip.title}`}
                      onClick={() => duplicateMutation.mutate(trip.id)}
                      className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900"
                    >
                      <Copy className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      title="Delete trip"
                      aria-label={`Delete ${trip.title}`}
                      onClick={() => {
                        if (window.confirm(`Delete "${trip.title}"?`)) {
                          deleteMutation.mutate(trip.id);
                        }
                      }}
                      className="rounded-lg p-1.5 text-slate-500 transition hover:bg-rose-50 hover:text-rose-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
