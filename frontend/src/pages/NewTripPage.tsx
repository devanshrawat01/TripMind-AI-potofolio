import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles } from 'lucide-react';
import { api } from '../lib/api';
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

function futureIso(daysFromNow: number): string {
  const d = new Date();
  d.setDate(d.getDate() + daysFromNow);
  return d.toISOString().slice(0, 10);
}

export const NewTripPage: React.FC = () => {
  const navigate = useNavigate();

  const [origin, setOrigin] = useState('Delhi');
  const [destination, setDestination] = useState('Jaipur');
  const [startDate, setStartDate] = useState(futureIso(3));
  const [endDate, setEndDate] = useState(futureIso(5));
  const [travelers, setTravelers] = useState(2);
  const [budgetInr, setBudgetInr] = useState(35000);
  const [budgetTier, setBudgetTier] = useState<BudgetTier>('mid');
  const [pace, setPace] = useState<TravelPace>('balanced');
  const [interests, setInterests] = useState<string[]>(['heritage', 'food']);
  const [notes, setNotes] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const toggleInterest = (tag: string) => {
    setInterests((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (destination.trim().length < 2) {
      setError('Please enter a destination city.');
      return;
    }
    if (endDate < startDate) {
      setError('End date must be on or after start date.');
      return;
    }
    if (budgetInr <= 0) {
      setError('Please enter a valid INR budget.');
      return;
    }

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
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
          Plan a new trip
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          We generate a schedule, run our deterministic Reality Checker, and estimate INR costs.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      <form
        onSubmit={handleSubmit}
        className="space-y-6 rounded-3xl border border-slate-200 bg-white p-6 shadow-card sm:p-8"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="origin" className="block text-xs font-semibold text-slate-700">
              Starting city
            </label>
            <input
              id="origin"
              type="text"
              required
              value={origin}
              onChange={(e) => setOrigin(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
          <div>
            <label htmlFor="destination" className="block text-xs font-semibold text-slate-700">
              Destination
            </label>
            <input
              id="destination"
              type="text"
              required
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              placeholder="e.g., Jaipur, Goa, Rishikesh"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="start-date" className="block text-xs font-semibold text-slate-700">
              Start date
            </label>
            <input
              id="start-date"
              type="date"
              required
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
          <div>
            <label htmlFor="end-date" className="block text-xs font-semibold text-slate-700">
              End date
            </label>
            <input
              id="end-date"
              type="date"
              required
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
          <div>
            <label htmlFor="travelers" className="block text-xs font-semibold text-slate-700">
              Travelers
            </label>
            <input
              id="travelers"
              type="number"
              min={1}
              max={20}
              required
              value={travelers}
              onChange={(e) => setTravelers(Number(e.target.value))}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="budget" className="block text-xs font-semibold text-slate-700">
              Target budget (INR, total)
            </label>
            <input
              id="budget"
              type="number"
              min={1000}
              step={500}
              required
              value={budgetInr}
              onChange={(e) => setBudgetInr(Number(e.target.value))}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <div>
            <span className="block text-xs font-semibold text-slate-700">Comfort tier</span>
            <div className="mt-1 flex rounded-xl bg-slate-100 p-1 text-xs font-medium">
              {(['budget', 'mid', 'luxury'] as BudgetTier[]).map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setBudgetTier(t)}
                  className={`flex-1 rounded-lg py-2 capitalize transition ${
                    budgetTier === t ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500'
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>

          <div>
            <span className="block text-xs font-semibold text-slate-700">Daily pace</span>
            <div className="mt-1 flex rounded-xl bg-slate-100 p-1 text-xs font-medium">
              {(['relaxed', 'balanced', 'packed'] as TravelPace[]).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPace(p)}
                  className={`flex-1 rounded-lg py-2 capitalize transition ${
                    pace === p ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div>
          <span className="block text-xs font-semibold text-slate-700">Interests</span>
          <div className="mt-2 flex flex-wrap gap-2">
            {INTEREST_OPTIONS.map((tag) => {
              const selected = interests.includes(tag);
              return (
                <button
                  key={tag}
                  type="button"
                  onClick={() => toggleInterest(tag)}
                  className={`rounded-full border px-3.5 py-1.5 text-xs font-medium capitalize transition ${
                    selected
                      ? 'border-brand-500 bg-brand-50 text-brand-700'
                      : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
                  }`}
                >
                  {tag}
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <label htmlFor="notes" className="block text-xs font-semibold text-slate-700">
            Notes (optional)
          </label>
          <textarea
            id="notes"
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Vegetarian food preference, traveling with elders, etc."
            className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-500 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-600 disabled:opacity-60"
        >
          <Sparkles className="h-4 w-4" />
          {submitting ? 'Generating & Reality Checking...' : 'Generate itinerary'}
        </button>
      </form>
    </div>
  );
};
