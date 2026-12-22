import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft,
  Clock,
  Download,
  History,
  MapPin,
  Share2,
  Umbrella,
  Users,
} from 'lucide-react';
import { api } from '../lib/api';
import { destinationGradient, formatINR, formatShortDate } from '../lib/format';
import { exportTripToPdf } from '../lib/pdf';
import type { BudgetReport } from '../types/api';
import { EstimateBadge, SourceBadge, VerdictBadge } from '../components/Badges';
import { BudgetPanel } from '../components/BudgetPanel';
import { ChecklistTab } from '../components/ChecklistTab';
import { CompanionPanel } from '../components/CompanionPanel';
import { ErrorBanner, LoadingSkeleton } from '../components/Feedback';
import { HiddenGemsTab } from '../components/HiddenGemsTab';
import { RealityPanel } from '../components/RealityPanel';
import { RouteMap } from '../components/RouteMap';
import { WeatherStrip } from '../components/WeatherStrip';

type ActiveTab = 'itinerary' | 'gems' | 'checklist';

export const TripDetailsPage: React.FC = () => {
  const { id } = useParams();
  const tripId = Number(id);
  const qc = useQueryClient();

  const [activeDay, setActiveDay] = useState(1);
  const [activeTab, setActiveTab] = useState<ActiveTab>('itinerary');
  const [companionSending, setCompanionSending] = useState(false);
  const [optimizing, setOptimizing] = useState(false);
  const [adapting, setAdapting] = useState(false);
  const [adaptMessage, setAdaptMessage] = useState<string | null>(null);
  const [budgetUpdating, setBudgetUpdating] = useState(false);
  const [previewBudget, setPreviewBudget] = useState<BudgetReport | null>(null);
  const [shareMsg, setShareMsg] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const tripQuery = useQuery({
    queryKey: ['trip', tripId],
    queryFn: () => api.getTrip(tripId),
    enabled: Number.isFinite(tripId),
  });

  const weatherQuery = useQuery({
    queryKey: ['weather', tripId],
    queryFn: () => api.getWeather(tripId),
    enabled: Number.isFinite(tripId) && Boolean(tripQuery.data),
  });

  const roadRouteQuery = useQuery({
    queryKey: ['route', tripId, activeDay, tripQuery.data?.version_count],
    queryFn: () => api.getRoadRoute(tripId, activeDay, 'driving'),
    enabled: Number.isFinite(tripId) && Boolean(tripQuery.data) && activeTab === 'itinerary',
  });

  const gemsQuery = useQuery({
    queryKey: ['gems', tripQuery.data?.destination],
    queryFn: () =>
      api.getHiddenGems(
        tripQuery.data!.destination,
        tripQuery.data!.request_json.interests || ['culture', 'food']
      ),
    enabled: activeTab === 'gems' && Boolean(tripQuery.data),
  });

  const checklistQuery = useQuery({
    queryKey: ['checklist', tripId],
    queryFn: () => api.getChecklist(tripId),
    enabled: activeTab === 'checklist' && Boolean(tripQuery.data),
  });

  if (tripQuery.isLoading) return <LoadingSkeleton rows={4} />;
  if (tripQuery.error || !tripQuery.data) {
    return (
      <ErrorBanner
        message={tripQuery.error instanceof Error ? tripQuery.error.message : 'Trip not found.'}
      />
    );
  }

  const trip = tripQuery.data;
  const itinerary = trip.itinerary_json;
  const currentDay =
    itinerary.days.find((d) => d.day_number === activeDay) || itinerary.days[0];
  const budgetReport = previewBudget || trip.budget_report_json;

  const handleCompanion = async (instruction: string) => {
    setActionError(null);
    setCompanionSending(true);
    try {
      const res = await api.modifyTrip(tripId, instruction);
      qc.setQueryData(['trip', tripId], res.trip);
      setPreviewBudget(null);
      return res;
    } finally {
      setCompanionSending(false);
    }
  };

  const handleOptimize = async (dayNumber?: number) => {
    setActionError(null);
    setOptimizing(true);
    try {
      const res = await api.optimizeRoute(tripId, dayNumber, true);
      if (res.trip) {
        qc.setQueryData(['trip', tripId], res.trip);
        setPreviewBudget(null);
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to optimize route.');
    } finally {
      setOptimizing(false);
    }
  };

  const handleAdapt = async () => {
    setActionError(null);
    setAdapting(true);
    try {
      const res = await api.adaptTrip(tripId);
      qc.setQueryData(['trip', tripId], res.trip);
      setAdaptMessage(res.message);
      setPreviewBudget(null);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to adapt itinerary for weather.');
    } finally {
      setAdapting(false);
    }
  };

  const handleBudgetSlider = async (newBudget: number, apply: boolean) => {
    setActionError(null);
    setBudgetUpdating(true);
    try {
      const updated = await api.reoptimizeBudget(tripId, newBudget, apply);
      if (apply) {
        setPreviewBudget(null);
        await qc.invalidateQueries({ queryKey: ['trip', tripId] });
      } else {
        setPreviewBudget(updated);
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to update target budget.');
    } finally {
      setBudgetUpdating(false);
    }
  };

  const handleShare = async () => {
    setActionError(null);
    try {
      const res = await api.shareTrip(tripId);
      const fullUrl = `${window.location.origin}${res.share_path}`;
      try {
        await navigator.clipboard.writeText(fullUrl);
        setShareMsg(`Public read-only link copied: ${fullUrl}`);
      } catch {
        setShareMsg(`Share link ready: ${fullUrl}`);
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Failed to create share link.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Back link */}
      <Link
        to="/dashboard"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 hover:text-slate-900"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to trips
      </Link>

      {/* Hero Banner */}
      <div
        className={`rounded-3xl bg-gradient-to-br ${destinationGradient(
          trip.destination
        )} p-6 text-white shadow-card sm:p-8`}
      >
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2 text-xs font-medium opacity-90">
              <span className="rounded-full bg-white/20 px-2.5 py-0.5">{trip.destination}</span>
              <span className="inline-flex items-center gap-1">
                <Users className="h-3.5 w-3.5" /> {trip.travelers} traveler(s)
              </span>
              <span className="inline-flex items-center gap-1">
                <History className="h-3.5 w-3.5" /> v{trip.version_count}
              </span>
              <span className="rounded-full bg-white/15 px-2.5 py-0.5 uppercase tracking-wide">
                {trip.provider_used} mode
              </span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{trip.title}</h1>
            <p className="max-w-2xl text-sm opacity-90">{itinerary.summary}</p>
            <p className="text-xs opacity-80">
              {formatShortDate(trip.start_date)} – {formatShortDate(trip.end_date)}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleShare}
              className="inline-flex items-center gap-1.5 rounded-xl bg-white/15 px-3.5 py-2 text-xs font-semibold text-white backdrop-blur transition hover:bg-white/25"
            >
              <Share2 className="h-4 w-4" />
              Share
            </button>
            <button
              type="button"
              onClick={() =>
                exportTripToPdf({
                  title: trip.title,
                  destination: trip.destination,
                  startDate: trip.start_date,
                  endDate: trip.end_date,
                  travelers: trip.travelers,
                  itinerary,
                  reality: trip.reality_report_json,
                  budget: budgetReport,
                })
              }
              className="inline-flex items-center gap-1.5 rounded-xl bg-white px-3.5 py-2 text-xs font-semibold text-slate-900 shadow-sm transition hover:bg-slate-100"
            >
              <Download className="h-4 w-4" />
              Export PDF
            </button>
          </div>
        </div>
      </div>

      {/* Notices */}
      {actionError && <ErrorBanner message={actionError} />}
      {trip.fallback_message && <ErrorBanner message={trip.fallback_message} tone="warn" />}
      {itinerary.notice && <ErrorBanner message={itinerary.notice} tone="warn" />}
      {shareMsg && (
        <div className="rounded-xl border border-brand-100 bg-brand-50 px-4 py-2.5 text-xs font-medium text-brand-700 break-all">
          {shareMsg}
        </div>
      )}

      {/* Weather Strip */}
      <WeatherStrip
        weather={weatherQuery.data}
        onAdapt={handleAdapt}
        adapting={adapting}
        adaptMessage={adaptMessage}
      />

      {/* Primary Section Tabs */}
      <div className="flex gap-1 rounded-2xl border border-slate-200 bg-white p-1.5 text-sm font-medium shadow-sm w-fit">
        {(
          [
            ['itinerary', 'Itinerary & Map'],
            ['gems', 'Hidden Gems'],
            ['checklist', 'Packing Checklist'],
          ] as Array<[ActiveTab, string]>
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setActiveTab(key)}
            className={`rounded-xl px-4 py-2 text-xs sm:text-sm transition ${
              activeTab === key
                ? 'bg-slate-900 text-white shadow-sm'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === 'gems' && (
        <HiddenGemsTab
          data={gemsQuery.data}
          isLoading={gemsQuery.isLoading}
          error={gemsQuery.error instanceof Error ? gemsQuery.error.message : null}
        />
      )}

      {activeTab === 'checklist' && (
        <ChecklistTab
          tripId={tripId}
          items={checklistQuery.data}
          isLoading={checklistQuery.isLoading}
        />
      )}

      {activeTab === 'itinerary' && (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left Column: Day Tabs + Activity Cards + Map */}
          <div className="space-y-5 lg:col-span-7">
            <div className="flex gap-2 overflow-x-auto pb-1">
              {itinerary.days.map((day) => (
                <button
                  key={day.day_number}
                  type="button"
                  onClick={() => setActiveDay(day.day_number)}
                  className={`shrink-0 rounded-xl border px-4 py-2 text-left text-xs transition ${
                    currentDay.day_number === day.day_number
                      ? 'border-brand-500 bg-brand-500 text-white shadow-sm'
                      : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300'
                  }`}
                >
                  <p className="font-semibold">Day {day.day_number}</p>
                  <p className="opacity-80">{day.date.slice(5)}</p>
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  Day {currentDay.day_number}: {currentDay.theme}
                </h2>
                {currentDay.weather_note && (
                  <p className="mt-0.5 inline-flex items-center gap-1 text-xs text-slate-500">
                    <Umbrella className="h-3.5 w-3.5 text-sky-600" />
                    {currentDay.weather_note}
                  </p>
                )}
              </div>
              <VerdictBadge verdict={trip.reality_report_json.verdict} />
            </div>

            <RouteMap
              activities={currentDay.activities}
              dayNumber={currentDay.day_number}
              roadRoute={roadRouteQuery.data}
              routeLoading={roadRouteQuery.isLoading}
            />

            {/* Activity Cards */}
            <div className="space-y-3">
              {currentDay.activities.map((act, idx) => (
                <article
                  key={act.id}
                  className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card transition hover:border-slate-300"
                >
                  <div className="flex items-start gap-3.5">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-500 text-xs font-bold text-white">
                      {idx + 1}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div>
                          <h3 className="text-sm font-semibold text-slate-900">{act.name}</h3>
                          <p className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                            <span className="inline-flex items-center gap-1 font-medium text-brand-700">
                              <Clock className="h-3.5 w-3.5" />
                              {act.start_time} – {act.end_time}
                            </span>
                            <span className="capitalize">{act.category}</span>
                            <span>{act.is_outdoor ? 'Outdoor' : 'Indoor'}</span>
                          </p>
                        </div>
                        <div className="flex flex-col items-end gap-1">
                          <span className="text-xs font-semibold text-slate-800">
                            {formatINR(act.estimated_cost_inr)}
                          </span>
                          <EstimateBadge label={act.cost_label || 'estimate'} />
                        </div>
                      </div>

                      {act.description && (
                        <p className="mt-2 text-xs leading-relaxed text-slate-600">
                          {act.description}
                        </p>
                      )}
                      {act.tips && (
                        <p className="mt-1.5 text-[11px] text-slate-500">💡 {act.tips}</p>
                      )}

                      <div className="mt-2.5 flex flex-wrap items-center gap-2">
                        <SourceBadge source={act.source} />
                        {act.suggested_location && (
                          <span className="text-[11px] text-slate-500">{act.suggested_location}</span>
                        )}
                        <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                          <MapPin className="h-3 w-3" />
                          {act.latitude.toFixed(3)}, {act.longitude.toFixed(3)}
                        </span>
                      </div>
                    </div>
                  </div>
                </article>
              ))}
            </div>

            {(currentDay.meal_suggestion ||
              currentDay.accommodation_suggestion ||
              currentDay.travel_suggestion ||
              currentDay.travel_notes) && (
              <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-xs text-slate-600 shadow-card sm:grid-cols-2">
                {currentDay.meal_suggestion && (
                  <div>
                    <p className="font-semibold text-slate-800">Meal suggestions (AI)</p>
                    <p className="mt-0.5">{currentDay.meal_suggestion}</p>
                  </div>
                )}
                {currentDay.accommodation_suggestion && (
                  <div>
                    <p className="font-semibold text-slate-800">Stay suggestions (AI)</p>
                    <p className="mt-0.5">{currentDay.accommodation_suggestion}</p>
                  </div>
                )}
                {currentDay.travel_suggestion && (
                  <div>
                    <p className="font-semibold text-slate-800">Local transit tip</p>
                    <p className="mt-0.5">{currentDay.travel_suggestion}</p>
                  </div>
                )}
                {currentDay.travel_notes && (
                  <div>
                    <p className="font-semibold text-slate-800">Day notes</p>
                    <p className="mt-0.5">{currentDay.travel_notes}</p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Right Column: Reality Panel + Budget Panel + AI Companion */}
          <div className="space-y-5 lg:col-span-5">
            <RealityPanel
              report={trip.reality_report_json}
              onApplyReorder={handleOptimize}
              optimizing={optimizing}
            />
            <BudgetPanel
              report={budgetReport}
              onBudgetPreview={handleBudgetSlider}
              updating={budgetUpdating}
            />
            <CompanionPanel
              onSendInstruction={handleCompanion}
              sending={companionSending}
            />
          </div>
        </div>
      )}
    </div>
  );
};
