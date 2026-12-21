import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Scale, Trophy } from 'lucide-react';
import { api } from '../lib/api';
import { formatINR } from '../lib/format';
import type { CompareResponse } from '../types/api';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/Feedback';

export const ComparePage: React.FC = () => {
  const tripsQuery = useQuery({
    queryKey: ['trips'],
    queryFn: () => api.listTrips(1, 50),
  });
  const [idA, setIdA] = useState<string>('');
  const [idB, setIdB] = useState<string>('');
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [comparing, setComparing] = useState(false);

  const runCompare = async () => {
    setError(null);
    if (!idA || !idB || idA === idB) {
      setError('Pick two different trips to compare.');
      return;
    }
    setComparing(true);
    try {
      const res = await api.compareTrips(Number(idA), Number(idB));
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Comparison failed.');
    } finally {
      setComparing(false);
    }
  };

  if (tripsQuery.isLoading) return <LoadingSkeleton rows={2} />;
  const items = tripsQuery.data?.items || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900">
          <Scale className="h-6 w-6 text-brand-600" />
          Compare Trips
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Compare two itineraries on Reality Score, estimated INR cost, distance, and travel time.
        </p>
      </div>

      {items.length < 2 ? (
        <EmptyState
          title="Need at least two trips"
          description="Generate or duplicate a trip from your dashboard to compare plans side by side."
        />
      ) : (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
          <div className="grid gap-4 sm:grid-cols-3 sm:items-end">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Trip A</label>
              <select
                value={idA}
                onChange={(e) => setIdA(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Select trip...</option>
                {items.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title} ({t.destination})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Trip B</label>
              <select
                value={idB}
                onChange={(e) => setIdB(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Select trip...</option>
                {items.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title} ({t.destination})
                  </option>
                ))}
              </select>
            </div>
            <button
              type="button"
              onClick={runCompare}
              disabled={comparing}
              className="rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-600 disabled:opacity-60"
            >
              {comparing ? 'Comparing...' : 'Compare'}
            </button>
          </div>
          {error && (
            <div className="mt-4">
              <ErrorBanner message={error} />
            </div>
          )}
        </div>
      )}

      {result && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Metric</th>
                <th className="px-4 py-3">{String(result.trip_a.title)}</th>
                <th className="px-4 py-3">{String(result.trip_b.title)}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {[
                ['Reality Score', `${result.trip_a.score}/100`, `${result.trip_b.score}/100`, result.winners.score],
                [
                  'Est. Total Cost',
                  formatINR(Number(result.trip_a.total_estimated_inr)),
                  formatINR(Number(result.trip_b.total_estimated_inr)),
                  result.winners.cost,
                ],
                [
                  'Per Person (est.)',
                  formatINR(Number(result.trip_a.per_person_inr)),
                  formatINR(Number(result.trip_b.per_person_inr)),
                  result.winners.cost,
                ],
                [
                  'Local Distance',
                  `${result.trip_a.total_distance_km} km`,
                  `${result.trip_b.total_distance_km} km`,
                  result.winners.distance,
                ],
                [
                  'Local Transit',
                  `${result.trip_a.total_travel_minutes} min`,
                  `${result.trip_b.total_travel_minutes} min`,
                  result.winners.travel_time,
                ],
              ].map(([label, valA, valB, winner]) => (
                <tr key={String(label)}>
                  <td className="px-4 py-3 font-medium text-slate-700">{label}</td>
                  <td className="px-4 py-3">
                    <span className={winner === 'a' ? 'inline-flex items-center gap-1 font-semibold text-emerald-700' : ''}>
                      {winner === 'a' && <Trophy className="h-3.5 w-3.5" />}
                      {valA}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className={winner === 'b' ? 'inline-flex items-center gap-1 font-semibold text-emerald-700' : ''}>
                      {winner === 'b' && <Trophy className="h-3.5 w-3.5" />}
                      {valB}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="border-t border-slate-100 px-4 py-2.5 text-xs text-slate-500">
            {result.disclaimer}
          </p>
        </div>
      )}
    </div>
  );
};
