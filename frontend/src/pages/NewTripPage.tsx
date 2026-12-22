import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Sparkles } from 'lucide-react';
import { api } from '../lib/api';
import { destinationPhoto } from '../lib/format';
import type { BudgetTier, TravelPace } from '../types/api';
import { ErrorBanner } from '../components/Feedback';

const INTEREST_OPTIONS = [
  'heritage',
  'food',
  'nature',
  'culture',
  'adventure',
  'shopping',
  'nightlife',
  'relaxation',
  'photography',
  'beaches',
];

const QUICK_DESTINATIONS = [
  { name: 'Jaipur', sub: 'Palaces & craft' },
  { name: 'Kyoto', sub: 'Temples & moss' },
  { name: 'Goa', sub: 'Courtyards & coast' },
  { name: 'Shimla', sub: 'Cedar & mist' },
];

function futureIso(daysFromNow: number): string {
  const d = new Date();
  d.setDate(d.getDate() + daysFromNow);
  return d.toISOString().slice(0, 10);
}

const STEPS = [
  { num: 1, label: 'Where & When' },
  { num: 2, label: 'Party & Budget' },
  { num: 3, label: 'Rhythm & Taste' },
];

export const NewTripPage: React.FC = () => {
  const navigate = useNavigate();
  const [params] = useSearchParams();

  const initialTier = (['budget', 'mid', 'luxury'].includes(params.get('tier') || '')
    ? params.get('tier')
    : 'mid') as BudgetTier;
  const initialPace = (['relaxed', 'balanced', 'packed'].includes(params.get('pace') || '')
    ? params.get('pace')
    : 'balanced') as TravelPace;

  const [step, setStep] = useState(1);
  const [origin, setOrigin] = useState(params.get('origin') || 'Delhi');
  const [destination, setDestination] = useState(params.get('destination') || 'Jaipur');
  const [startDate, setStartDate] = useState(futureIso(3));
  const [endDate, setEndDate] = useState(futureIso(5));
  const [travelers, setTravelers] = useState(2);
  const [budgetInr, setBudgetInr] = useState(35000);
  const [budgetTier, setBudgetTier] = useState<BudgetTier>(initialTier);
  const [pace, setPace] = useState<TravelPace>(initialPace);
  const [interests, setInterests] = useState<string[]>(['heritage', 'food']);
  const [accommodationPref, setAccommodationPref] = useState('');
  const [transportPref, setTransportPref] = useState('');
  const [notes, setNotes] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const toggleInterest = (tag: string) => {
    setInterests((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
  };

  const nextStep = () => {
    setError(null);
    if (step === 1) {
      if (destination.trim().length < 2) {
        setError('Please name your destination before turning the page.');
        return;
      }
      if (endDate < startDate) {
        setError('Return date must be on or after departure date.');
        return;
      }
    }
    if (step === 2 && budgetInr <= 0) {
      setError('Please enter a valid target budget in INR.');
      return;
    }
    setStep((s) => Math.min(3, s + 1));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (step < 3) {
      nextStep();
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const trip = await api.createTrip({
        origin: origin.trim(),
        destination: destination.trim(),
        start_date: startDate,
        end_date: endDate,
        travelers,
        budget_inr: budgetInr,
        budget_tier: budgetTier,
        pace,
        interests: interests.length ? interests : ['sightseeing', 'food'],
        accommodation_preference: accommodationPref.trim() || null,
        transport_preference: transportPref.trim() || null,
        notes: notes.trim() || null,
      });
      navigate(`/trips/${trip.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate trip.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-10">
      {/* Header */}
      <div className="border-b editorial-rule pb-6">
        <p className="editorial-kicker text-terracotta">Trip Atelier</p>
        <h1 className="mt-2 font-serif text-5xl font-normal text-forest sm:text-6xl">
          Commission a Journey
        </h1>
        <p className="mt-2 max-w-xl text-sm text-slateink-light">
          Three quiet steps. Our backend composes with Gemini AI, validates travel feasibility, and
          prepares your INR estimate ledger.
        </p>

        {/* Step Indicator */}
        <div className="mt-8 grid grid-cols-3 gap-4">
          {STEPS.map((s) => {
            const active = step === s.num;
            const done = step > s.num;
            return (
              <button
                key={s.num}
                type="button"
                onClick={() => (s.num < step ? setStep(s.num) : undefined)}
                className={`border-t-2 pt-3 text-left transition ${
                  active
                    ? 'border-terracotta text-forest'
                    : done
                      ? 'border-forest text-forest'
                      : 'border-stone/40 text-stone-muted'
                }`}
              >
                <span className="font-serif text-xl italic">0{s.num}</span>
                <p className="text-[10px] font-semibold uppercase tracking-[0.18em]">{s.label}</p>
              </button>
            );
          })}
        </div>
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="grid gap-8 lg:grid-cols-12">
        {/* Form Sheet */}
        <form
          onSubmit={handleSubmit}
          className="space-y-8 border editorial-rule bg-paper p-7 shadow-editorial sm:p-10 lg:col-span-8"
        >
          {step === 1 && (
            <div className="space-y-8 animate-fade-rise">
              <div>
                <p className="editorial-kicker mb-4">Quick Inspiration</p>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {QUICK_DESTINATIONS.map((qd) => (
                    <button
                      key={qd.name}
                      type="button"
                      onClick={() => setDestination(qd.name)}
                      className={`group overflow-hidden border text-left transition ${
                        destination.toLowerCase() === qd.name.toLowerCase()
                          ? 'border-terracotta'
                          : 'border-stone/40 hover:border-forest'
                      }`}
                    >
                      <img
                        src={destinationPhoto(qd.name)}
                        alt={qd.name}
                        className="aspect-[4/3] w-full object-cover"
                      />
                      <div className="bg-ivory px-2.5 py-2">
                        <p className="font-serif text-lg leading-none text-forest">{qd.name}</p>
                        <p className="mt-0.5 text-[10px] text-stone-muted">{qd.sub}</p>
                      </div>
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid gap-6 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="origin"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Starting city
                  </label>
                  <input
                    id="origin"
                    type="text"
                    required
                    value={origin}
                    onChange={(e) => setOrigin(e.target.value)}
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 font-serif text-2xl text-forest outline-none focus:border-terracotta"
                  />
                </div>
                <div>
                  <label
                    htmlFor="destination"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Destination
                  </label>
                  <input
                    id="destination"
                    type="text"
                    required
                    value={destination}
                    onChange={(e) => setDestination(e.target.value)}
                    placeholder="Jaipur, Goa, Kyoto..."
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 font-serif text-2xl text-forest placeholder:text-stone outline-none focus:border-terracotta"
                  />
                </div>
              </div>

              <div className="grid gap-6 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="start-date"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Departure date
                  </label>
                  <input
                    id="start-date"
                    type="date"
                    required
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 text-sm text-forest outline-none focus:border-terracotta"
                  />
                </div>
                <div>
                  <label
                    htmlFor="end-date"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Return date
                  </label>
                  <input
                    id="end-date"
                    type="date"
                    required
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 text-sm text-forest outline-none focus:border-terracotta"
                  />
                </div>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-8 animate-fade-rise">
              <div className="grid gap-6 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="travelers"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Number of travellers
                  </label>
                  <input
                    id="travelers"
                    type="number"
                    min={1}
                    max={20}
                    required
                    value={travelers}
                    onChange={(e) => setTravelers(Number(e.target.value))}
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 font-serif text-3xl text-forest outline-none focus:border-terracotta"
                  />
                </div>
                <div>
                  <label
                    htmlFor="budget"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Target total budget (INR)
                  </label>
                  <input
                    id="budget"
                    type="number"
                    min={1000}
                    step={500}
                    required
                    value={budgetInr}
                    onChange={(e) => setBudgetInr(Number(e.target.value))}
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 font-serif text-3xl text-forest outline-none focus:border-terracotta"
                  />
                </div>
              </div>

              <div>
                <span className="editorial-kicker">Comfort Tier</span>
                <div className="mt-3 grid grid-cols-3 gap-3">
                  {(
                    [
                      ['budget', 'Budget', 'Thoughtful guesthouses & local fare'],
                      ['mid', 'Comfort', 'Boutique stays & curated tables'],
                      ['luxury', 'Luxury', 'Heritage suites & unhurried transfers'],
                    ] as Array<[BudgetTier, string, string]>
                  ).map(([tier, title, sub]) => (
                    <button
                      key={tier}
                      type="button"
                      onClick={() => setBudgetTier(tier)}
                      className={`border p-4 text-left transition ${
                        budgetTier === tier
                          ? 'border-terracotta bg-ivory'
                          : 'border-stone/40 bg-transparent hover:border-forest'
                      }`}
                    >
                      <p className="font-serif text-2xl text-forest">{title}</p>
                      <p className="mt-1 text-[11px] leading-snug text-stone-muted">{sub}</p>
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid gap-6 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="accom-pref"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Stay preference (optional)
                  </label>
                  <input
                    id="accom-pref"
                    type="text"
                    value={accommodationPref}
                    onChange={(e) => setAccommodationPref(e.target.value)}
                    placeholder="e.g., Heritage haveli, quiet homestay"
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2 text-sm text-forest placeholder:text-stone outline-none focus:border-terracotta"
                  />
                </div>
                <div>
                  <label
                    htmlFor="trans-pref"
                    className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                  >
                    Transit preference (optional)
                  </label>
                  <input
                    id="trans-pref"
                    type="text"
                    value={transportPref}
                    onChange={(e) => setTransportPref(e.target.value)}
                    placeholder="e.g., Scenic train, private car"
                    className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2 text-sm text-forest placeholder:text-stone outline-none focus:border-terracotta"
                  />
                </div>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-8 animate-fade-rise">
              <div>
                <span className="editorial-kicker">Daily Rhythm</span>
                <div className="mt-3 grid grid-cols-3 gap-3">
                  {(
                    [
                      ['relaxed', 'Relaxed', '3 unhurried stops / day'],
                      ['balanced', 'Balanced', '4 classic stops / day'],
                      ['packed', 'Packed', '5 brisk stops / day'],
                    ] as Array<[TravelPace, string, string]>
                  ).map(([p, title, sub]) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => setPace(p)}
                      className={`border p-4 text-left transition ${
                        pace === p
                          ? 'border-terracotta bg-ivory'
                          : 'border-stone/40 bg-transparent hover:border-forest'
                      }`}
                    >
                      <p className="font-serif text-2xl text-forest">{title}</p>
                      <p className="mt-1 text-[11px] text-stone-muted">{sub}</p>
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <span className="editorial-kicker">Interests &amp; Mood</span>
                <div className="mt-3 flex flex-wrap gap-2">
                  {INTEREST_OPTIONS.map((tag) => {
                    const selected = interests.includes(tag);
                    return (
                      <button
                        key={tag}
                        type="button"
                        onClick={() => toggleInterest(tag)}
                        className={`border px-4 py-2 text-[11px] font-semibold uppercase tracking-[0.14em] transition ${
                          selected
                            ? 'border-forest bg-forest text-ivory'
                            : 'border-stone/50 bg-ivory text-slateink hover:border-terracotta'
                        }`}
                      >
                        {tag}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <label
                  htmlFor="notes"
                  className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
                >
                  Journal notes (optional)
                </label>
                <textarea
                  id="notes"
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Vegetarian dining, golden-hour photography, travelling with elders..."
                  className="mt-2 w-full border border-stone/50 bg-ivory p-3.5 text-sm text-forest placeholder:text-stone outline-none focus:border-terracotta"
                />
              </div>
            </div>
          )}

          {/* Step Controls */}
          <div className="flex items-center justify-between border-t editorial-rule pt-6">
            {step > 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => Math.max(1, s - 1))}
                className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-forest hover:text-terracotta"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Previous
              </button>
            ) : (
              <span />
            )}

            {step < 3 ? (
              <button
                type="button"
                onClick={nextStep}
                className="inline-flex items-center gap-2 bg-forest px-7 py-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory transition hover:bg-terracotta"
              >
                Continue
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex items-center gap-2 bg-terracotta px-8 py-3.5 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory transition hover:bg-forest disabled:opacity-60"
              >
                <Sparkles className="h-3.5 w-3.5" />
                {submitting ? 'Composing & Auditing...' : 'Generate itinerary'}
              </button>
            )}
          </div>
        </form>

        {/* Live Editorial Preview Card */}
        <aside className="hidden lg:col-span-4 lg:block">
          <div className="sticky top-28 border editorial-rule bg-paper p-3">
            <img
              src={destinationPhoto(destination || 'Jaipur')}
              alt={destination || 'Destination'}
              className="aspect-[3/4] w-full object-cover"
            />
            <div className="space-y-1 p-3">
              <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-terracotta">
                Live Dispatch Brief
              </p>
              <p className="font-serif text-3xl text-forest">{destination || 'Untitled'}</p>
              <p className="text-xs text-slateink-light">
                From {origin || '—'} · {travelers} traveller(s) · {pace}
              </p>
              <p className="pt-1 text-[11px] text-stone-muted">
                {startDate} → {endDate}
              </p>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
};
