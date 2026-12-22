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
import {
  destinationCoordinatesCaption,
  destinationPhoto,
  formatINR,
  formatShortDate,
} from '../lib/format';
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
    <div className="space-y-8">
      <Link
        to="/dashboard"
        className="editorial-link text-[11px] font-semibold uppercase tracking-[0.2em] text-forest hover:text-terracotta"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to journal
      </Link>

      {/* Editorial Cover Banner */}
      <div className="relative overflow-hidden border border-stone/50 bg-forest text-ivory shadow-editorial">
        <img
          src={destinationPhoto(trip.destination)}
          alt={trip.destination}
          className="h-72 w-full object-cover opacity-75 sm:h-80"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-forest/95 via-forest/45 to-forest/20" />

        <div className="absolute inset-0 flex flex-col justify-between p-6 sm:p-10">
          <div className="flex flex-wrap items-center justify-between gap-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-ivory/85">
            <span>{destinationCoordinatesCaption(trip.destination)}</span>
            <div className="flex flex-wrap items-center gap-2">
              <span className="border border-ivory/35 bg-forest/60 px-2.5 py-0.5 backdrop-blur-sm">
                {trip.provider_used} mode
              </span>
              <span className="inline-flex items-center gap-1 border border-ivory/35 bg-forest/60 px-2.5 py-0.5 backdrop-blur-sm">
                <History className="h-3 w-3" /> v{trip.version_count}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-end justify-between gap-6">
            <div className="space-y-2">
              <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-terracotta-light">
                {trip.destination} · {formatShortDate(trip.start_date)} –{' '}
                {formatShortDate(trip.end_date)}
              </p>
              <h1 className="font-serif text-4xl font-normal leading-tight text-ivory sm:text-6xl">
                {trip.title}
              </h1>
              <p className="max-w-2xl text-xs leading-relaxed text-ivory/85 sm:text-sm">
                {itinerary.summary}
              </p>
              <p className="inline-flex items-center gap-1.5 text-[11px] uppercase tracking-[0.14em] text-ivory/75">
                <Users className="h-3.5 w-3.5" /> {trip.travelers} traveller(s)
              </p>
            </div>

            <div className="flex flex-wrap gap-2.5">
              <button
                type="button"
                onClick={handleShare}
                className="inline-flex items-center gap-1.5 border border-ivory/50 bg-forest/50 px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-ivory backdrop-blur-sm transition hover:border-ivory hover:bg-ivory hover:text-forest"
              >
                <Share2 className="h-3.5 w-3.5" />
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
                className="inline-flex items-center gap-1.5 bg-terracotta px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-ivory transition hover:bg-terracotta-dark"
              >
                <Download className="h-3.5 w-3.5" />
                Export PDF
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Notices */}
      {actionError && <ErrorBanner message={actionError} />}
      {trip.fallback_message && <ErrorBanner message={trip.fallback_message} tone="warn" />}
      {itinerary.notice && <ErrorBanner message={itinerary.notice} tone="warn" />}
      {shareMsg && (
        <div className="break-all border-l-2 border-forest bg-paper px-4 py-3 text-xs text-forest">
          {shareMsg}
        </div>
      )}

      {/* Atmosphere / Weather Strip */}
      <WeatherStrip
        weather={weatherQuery.data}
        onAdapt={handleAdapt}
        adapting={adapting}
        adaptMessage={adaptMessage}
      />

      {/* Editorial Underline Tabs */}
      <div className="flex gap-8 border-b editorial-rule">
        {(
          [
            ['itinerary', 'Itinerary & Cartography'],
            ['gems', 'Hidden Gems'],
            ['checklist', 'Packing Ledger'],
          ] as Array<[ActiveTab, string]>
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setActiveTab(key)}
            className={`border-b-2 pb-3 text-[11px] font-semibold uppercase tracking-[0.2em] transition ${
              activeTab === key
                ? 'border-terracotta text-forest'
                : 'border-transparent text-stone-muted hover:text-forest'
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
        <div className="grid gap-10 lg:grid-cols-12">
          {/* Left Column: Day Selector + Vintage Map + Editorial Timeline */}
          <div className="space-y-8 lg:col-span-7">
            <div className="no-scrollbar flex gap-3 overflow-x-auto pb-1">
              {itinerary.days.map((day) => {
                const selected = currentDay.day_number === day.day_number;
                return (
                  <button
                    key={day.day_number}
                    type="button"
                    onClick={() => setActiveDay(day.day_number)}
                    className={`shrink-0 border px-5 py-2.5 text-left transition ${
                      selected
                        ? 'border-forest bg-forest text-ivory'
                        : 'border-stone/50 bg-paper text-forest hover:border-terracotta'
                    }`}
                  >
                    <p className="font-serif text-xl italic leading-none">
                      Day {String(day.day_number).padStart(2, '0')}
                    </p>
                    <p className="mt-1 text-[10px] uppercase tracking-[0.14em] opacity-75">
                      {day.date.slice(5)}
                    </p>
                  </button>
                );
              })}
            </div>

            <div className="flex flex-wrap items-end justify-between gap-3 border-b editorial-rule pb-4">
              <div>
                <p className="editorial-kicker text-terracotta">
                  Chapter {String(currentDay.day_number).padStart(2, '0')}
                </p>
                <h2 className="mt-1 font-serif text-4xl font-normal text-forest">
                  {currentDay.theme}
                </h2>
                {currentDay.weather_note && (
                  <p className="mt-1 inline-flex items-center gap-1.5 text-xs italic text-slateink-light">
                    <Umbrella className="h-3.5 w-3.5 text-terracotta" />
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

            {/* Editorial Vertical Timeline */}
            <div className="relative pl-6 sm:pl-8">
              <div className="absolute bottom-4 left-[11px] top-4 w-[1px] bg-stone/55 sm:left-[15px]" />

              <div className="space-y-6">
                {currentDay.activities.map((act, idx) => (
                  <article key={act.id} className="relative">
                    <span
                      className={`absolute -left-6 top-5 flex h-6 w-6 items-center justify-center rounded-full border-2 border-ivory font-serif text-xs font-semibold text-ivory sm:-left-8 sm:h-8 sm:w-8 sm:text-sm ${
                        idx === 0 ? 'bg-terracotta' : 'bg-forest'
                      }`}
                    >
                      {idx + 1}
                    </span>

                    <div className="border editorial-rule bg-paper p-5 transition hover:border-forest/50 sm:p-6">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <p className="flex flex-wrap items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-terracotta-dark">
                            <Clock className="h-3 w-3" />
                            <span>
                              {act.start_time} – {act.end_time}
                            </span>
                            <span className="text-stone">·</span>
                            <span className="text-stone-muted">{act.category}</span>
                            <span className="text-stone">·</span>
                            <span className="text-stone-muted">
                              {act.is_outdoor ? 'Outdoor' : 'Indoor'}
                            </span>
                          </p>
                          <h3 className="mt-1.5 font-serif text-2xl font-medium text-forest">
                            {act.name}
                          </h3>
                        </div>
                        <div className="flex flex-col items-end gap-1">
                          <span className="font-serif text-xl font-medium text-forest">
                            {formatINR(act.estimated_cost_inr)}
                          </span>
                          <EstimateBadge label={act.cost_label || 'estimate'} />
                        </div>
                      </div>

                      {act.description && (
                        <p className="mt-3 text-sm leading-relaxed text-slateink-light">
                          {act.description}
                        </p>
                      )}
                      {act.tips && (
                        <p className="mt-3 border-l-2 border-stone/60 pl-3 text-xs italic text-stone-muted">
                          {act.tips}
                        </p>
                      )}

                      <div className="mt-4 flex flex-wrap items-center gap-3 border-t editorial-rule pt-3">
                        <SourceBadge source={act.source} />
                        {act.suggested_location && (
                          <span className="text-[11px] text-slateink-light">
                            {act.suggested_location}
                          </span>
                        )}
                        <span className="inline-flex items-center gap-1 text-[10px] tracking-[0.1em] text-stone-muted">
                          <MapPin className="h-3 w-3" />
                          {act.latitude.toFixed(3)}, {act.longitude.toFixed(3)}
                        </span>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </div>

            {/* Day-Level Editorial Notes */}
            {(currentDay.meal_suggestion ||
              currentDay.accommodation_suggestion ||
              currentDay.travel_suggestion ||
              currentDay.travel_notes) && (
              <div className="grid gap-5 border-y editorial-rule bg-paper p-6 text-xs text-slateink-light sm:grid-cols-2">
                {currentDay.meal_suggestion && (
                  <div>
                    <p className="editorial-kicker text-terracotta">Table &amp; Meals (AI)</p>
                    <p className="mt-1.5 leading-relaxed">{currentDay.meal_suggestion}</p>
                  </div>
                )}
                {currentDay.accommodation_suggestion && (
                  <div>
                    <p className="editorial-kicker text-terracotta">Where to Rest (AI)</p>
                    <p className="mt-1.5 leading-relaxed">{currentDay.accommodation_suggestion}</p>
                  </div>
                )}
                {currentDay.travel_suggestion && (
                  <div>
                    <p className="editorial-kicker text-forest">Local Transit</p>
                    <p className="mt-1.5 leading-relaxed">{currentDay.travel_suggestion}</p>
                  </div>
                )}
                {currentDay.travel_notes && (
                  <div>
                    <p className="editorial-kicker text-forest">Field Notes</p>
                    <p className="mt-1.5 leading-relaxed">{currentDay.travel_notes}</p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Right Column: Reality Panel + Budget Ledger + AI Companion */}
          <div className="space-y-6 lg:col-span-5">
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
