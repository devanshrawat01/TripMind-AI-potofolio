import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Award } from 'lucide-react';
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
      setError('Please select two distinct journeys to compare.');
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
    <div className="mx-auto max-w-5xl space-y-8">
      <div className="border-b editorial-rule pb-6">
        <p className="editorial-kicker text-terracotta">Side-by-Side Ledger</p>
        <h1 className="mt-2 font-serif text-5xl font-normal text-forest">Compare Journeys</h1>
        <p className="mt-2 text-sm text-slateink-light">
          Weigh two itineraries across Reality Score, estimated INR spend, distance, and transit
          rhythm.
        </p>
      </div>

      {items.length < 2 ? (
        <EmptyState
          title="Two journeys required"
          description="Commission or duplicate a trip from your journal to set two routes side by side."
        />
      ) : (
        <div className="border editorial-rule bg-paper p-6 sm:p-8">
          <div className="grid gap-6 sm:grid-cols-3 sm:items-end">
            <div>
              <label className="editorial-kicker block">Journey A</label>
              <select
                value={idA}
                onChange={(e) => setIdA(e.target.value)}
                className="mt-2 w-full border-b border-stone/70 bg-transparent py-2 font-serif text-xl text-forest outline-none focus:border-terracotta"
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
              <label className="editorial-kicker block">Journey B</label>
              <select
                value={idB}
                onChange={(e) => setIdB(e.target.value)}
                className="mt-2 w-full border-b border-stone/70 bg-transparent py-2 font-serif text-xl text-forest outline-none focus:border-terracotta"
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
              className="bg-forest px-6 py-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory transition hover:bg-terracotta disabled:opacity-60"
            >
              {comparing ? 'Comparing...' : 'Compare'}
            </button>
          </div>
          {error && (
            <div className="mt-5">
              <ErrorBanner message={error} />
            </div>
          )}
        </div>
      )}

      {result && (
        <div className="overflow-hidden border editorial-rule bg-paper">
          <table className="w-full text-left text-sm">
            <thead className="border-b editorial-rule bg-ivory text-[10px] font-semibold uppercase tracking-[0.18em] text-stone-muted">
              <tr>
                <th className="px-6 py-4">Measure</th>
                <th className="px-6 py-4 text-forest">{String(result.trip_a.title)}</th>
                <th className="px-6 py-4 text-forest">{String(result.trip_b.title)}</th>
              </tr>
            </thead>
            <tbody className="divide-y editorial-rule">
              {[
                [
                  'Reality Score',
                  `${result.trip_a.score} / 100`,
                  `${result.trip_b.score} / 100`,
                  result.winners.score,
                ],
                [
                  'Est. Total Cost',
                  formatINR(Number(result.trip_a.total_estimated_inr)),
                  formatINR(Number(result.trip_b.total_estimated_inr)),
                  result.winners.cost,
                ],
                [
                  'Per Traveller (est.)',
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
                  <td className="px-6 py-4 text-xs uppercase tracking-[0.14em] text-stone-muted">
                    {label}
                  </td>
                  <td className="px-6 py-4 font-serif text-xl text-forest">
                    <span
                      className={
                        winner === 'a'
                          ? 'inline-flex items-center gap-1.5 font-semibold text-terracotta-dark'
                          : ''
                      }
                    >
                      {winner === 'a' && <Award className="h-4 w-4" />}
                      {valA}
                    </span>
                  </td>
                  <td className="px-6 py-4 font-serif text-xl text-forest">
                    <span
                      className={
                        winner === 'b'
                          ? 'inline-flex items-center gap-1.5 font-semibold text-terracotta-dark'
                          : ''
                      }
                    >
                      {winner === 'b' && <Award className="h-4 w-4" />}
                      {valB}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="border-t editorial-rule bg-ivory px-6 py-3 text-[11px] italic text-stone-muted">
            {result.disclaimer}
          </p>
        </div>
      )}
    </div>
  );
};
