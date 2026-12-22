import React from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowUpRight, Copy, Plus, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import {
  destinationCoordinatesCaption,
  destinationPhoto,
  formatINR,
  formatShortDate,
} from '../lib/format';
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
    <div className="space-y-10">
      <div className="flex flex-wrap items-end justify-between gap-6 border-b editorial-rule pb-6">
        <div>
          <p className="editorial-kicker text-terracotta">Personal Archive</p>
          <h1 className="mt-2 font-serif text-5xl font-normal text-forest sm:text-6xl">
            Your Journeys
          </h1>
          <p className="mt-2 max-w-xl text-sm text-slateink-light">
            Open any dispatch to study its cartography, real road distances, live weather, and
            curated day-by-day schedule.
          </p>
        </div>
        <Link
          to="/trips/new"
          className="inline-flex items-center gap-2 bg-forest px-5 py-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory transition hover:bg-terracotta"
        >
          <Plus className="h-3.5 w-3.5" />
          New Journey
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
          title="Your journal is waiting for its first chapter"
          description="Commission your first itinerary to receive a reality-checked schedule, vintage-toned route map, and honest INR estimate."
          action={
            <Link
              to="/trips/new"
              className="inline-flex items-center gap-2 bg-forest px-6 py-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory hover:bg-terracotta"
            >
              <Plus className="h-3.5 w-3.5" />
              Plan your first trip
            </Link>
          }
        />
      )}

      {data && data.items.length > 0 && (
        <div className="grid gap-10 sm:grid-cols-2 lg:grid-cols-3">
          {data.items.map((trip, index) => (
            <article key={trip.id} className="group flex flex-col border editorial-rule bg-paper">
              <Link to={`/trips/${trip.id}`} className="block overflow-hidden">
                <div className="relative aspect-[4/3] overflow-hidden bg-forest">
                  <img
                    src={destinationPhoto(trip.destination)}
                    alt={trip.destination}
                    className="h-full w-full object-cover transition duration-700 group-hover:scale-[1.04]"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-forest/75 via-transparent to-forest/15" />
                  <div className="absolute left-4 top-4 border border-ivory/40 bg-forest/70 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-[0.18em] text-ivory backdrop-blur-sm">
                    No. {String(index + 1).padStart(2, '0')}
                  </div>
                  <div className="absolute bottom-3 left-4 right-4 flex items-end justify-between text-ivory">
                    <span className="text-[10px] font-semibold uppercase tracking-[0.18em] opacity-90">
                      {trip.destination}
                    </span>
                    <span className="font-serif text-xl italic">Score {trip.score}</span>
                  </div>
                </div>
              </Link>

              <div className="flex flex-1 flex-col justify-between p-5">
                <div>
                  <p className="text-[10px] uppercase tracking-[0.16em] text-stone-muted">
                    {destinationCoordinatesCaption(trip.destination)}
                  </p>
                  <Link to={`/trips/${trip.id}`}>
                    <h2 className="mt-1.5 line-clamp-1 font-serif text-2xl font-medium text-forest transition group-hover:text-terracotta">
                      {trip.title}
                    </h2>
                  </Link>
                  <p className="mt-2 text-xs text-slateink-light">
                    {formatShortDate(trip.start_date)} – {formatShortDate(trip.end_date)} ·{' '}
                    {trip.travelers} traveller(s)
                  </p>

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t editorial-rule pt-3">
                    <div>
                      <span className="font-serif text-xl font-medium text-forest">
                        {formatINR(trip.total_estimated_inr)}
                      </span>
                      <span className="ml-2">
                        <EstimateBadge label="est." />
                      </span>
                    </div>
                    <VerdictBadge verdict={trip.verdict} />
                  </div>
                </div>

                <div className="mt-5 flex items-center justify-between border-t editorial-rule pt-3">
                  <Link
                    to={`/trips/${trip.id}`}
                    className="editorial-link text-[11px] font-semibold uppercase tracking-[0.18em] text-forest hover:text-terracotta"
                  >
                    Open journal
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      title="Duplicate trip"
                      aria-label={`Duplicate ${trip.title}`}
                      onClick={() => duplicateMutation.mutate(trip.id)}
                      className="p-1.5 text-stone-muted transition hover:text-forest"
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
                      className="p-1.5 text-stone-muted transition hover:text-[#8A3B2B]"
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
