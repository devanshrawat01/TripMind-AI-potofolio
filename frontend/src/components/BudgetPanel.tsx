import React, { useState } from 'react';
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { SlidersHorizontal, TrendingDown } from 'lucide-react';
import type { BudgetReport } from '../types/api';
import { formatINR } from '../lib/format';
import { EstimateBadge } from './Badges';

interface BudgetPanelProps {
  report: BudgetReport;
  onBudgetPreview?: (newBudget: number, apply: boolean) => Promise<void>;
  updating?: boolean;
}

const COLORS = ['#263C32', '#B96F48', '#303B40', '#A6A18C', '#7E7966', '#C9C4B2'];

export const BudgetPanel: React.FC<BudgetPanelProps> = ({
  report,
  onBudgetPreview,
  updating = false,
}) => {
  const [sliderValue, setSliderValue] = useState<number>(Math.round(report.target_budget_inr));
  const minBudget = Math.max(5000, Math.round(report.target_budget_inr * 0.4));
  const maxBudget = Math.max(50000, Math.round(report.target_budget_inr * 2.2));

  const chartData = [
    { name: 'Stay', value: report.breakdown.accommodation_inr },
    { name: 'Food', value: report.breakdown.food_inr },
    { name: 'Intercity', value: report.breakdown.intercity_transport_inr },
    { name: 'Local', value: report.breakdown.local_transport_inr },
    { name: 'Activities', value: report.breakdown.activities_inr },
    { name: 'Buffer', value: report.breakdown.buffer_inr },
  ];

  return (
    <section className="border editorial-rule bg-paper p-6">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b editorial-rule pb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <p className="editorial-kicker">Ledger &amp; Estimate (INR)</p>
            <EstimateBadge label="All prices are estimates" />
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-2.5">
            <span className="font-serif text-4xl font-medium text-forest">
              {formatINR(report.total_estimated_inr)}
            </span>
            <span className="text-xs italic text-stone-muted">
              {formatINR(report.per_person_inr)} per traveller
            </span>
          </div>
        </div>
        <span
          className={`border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.16em] ${
            report.within_budget
              ? 'border-forest/35 bg-forest/10 text-forest'
              : 'border-[#8A3B2B]/40 bg-[#8A3B2B]/10 text-[#6E2D20]'
          }`}
        >
          {report.within_budget
            ? `${formatINR(report.difference_inr)} under`
            : `${formatINR(Math.abs(report.difference_inr))} over`}
        </span>
      </div>

      {/* Editorial Bar Breakdown */}
      <div className="mt-5 h-48 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 6, left: -12, bottom: 0 }}>
            <XAxis
              dataKey="name"
              tick={{ fontSize: 10, fill: '#526066', fontFamily: 'Plus Jakarta Sans' }}
              axisLine={{ stroke: '#A6A18C' }}
              tickLine={false}
            />
            <YAxis
              tick={{ fontSize: 10, fill: '#7E7966', fontFamily: 'Plus Jakarta Sans' }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => `₹${Math.round(v / 1000)}k`}
            />
            <Tooltip
              formatter={(value: number) => [formatINR(value), 'Estimate']}
              contentStyle={{
                borderRadius: 0,
                backgroundColor: '#FAF7F0',
                borderColor: '#A6A18C',
                fontSize: 12,
                color: '#263C32',
              }}
            />
            <Bar dataKey="value" radius={[0, 0, 0, 0]}>
              {chartData.map((_, idx) => (
                <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Live Budget Slider */}
      {onBudgetPreview && (
        <div className="mt-5 border border-stone/45 bg-ivory p-4">
          <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-[0.14em] text-forest">
            <span className="flex items-center gap-1.5">
              <SlidersHorizontal className="h-3.5 w-3.5 text-terracotta" />
              Adjust Target Budget
            </span>
            <span className="font-serif text-lg font-medium tracking-normal text-terracotta-dark">
              {formatINR(sliderValue)}
            </span>
          </div>
          <input
            type="range"
            min={minBudget}
            max={maxBudget}
            step={1000}
            value={sliderValue}
            onChange={(e) => setSliderValue(Number(e.target.value))}
            className="editorial-slider mt-3 w-full"
            aria-label="Adjust target budget in INR"
          />
          <div className="mt-4 flex flex-wrap justify-end gap-2">
            <button
              type="button"
              disabled={updating}
              onClick={() => onBudgetPreview(sliderValue, false)}
              className="border border-forest/35 bg-transparent px-3.5 py-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-forest transition hover:border-forest hover:bg-forest/5 disabled:opacity-60"
            >
              Preview
            </button>
            <button
              type="button"
              disabled={updating}
              onClick={() => onBudgetPreview(sliderValue, true)}
              className="bg-forest px-3.5 py-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-ivory transition hover:bg-terracotta disabled:opacity-60"
            >
              {updating ? 'Updating...' : 'Apply target'}
            </button>
          </div>
        </div>
      )}

      {/* Savings Suggestions */}
      {report.suggestions.length > 0 && (
        <div className="mt-5 space-y-2.5">
          <p className="editorial-kicker">Notes on Economy</p>
          {report.suggestions.map((s, idx) => (
            <div
              key={idx}
              className="flex items-start justify-between gap-3 border-b editorial-rule pb-2.5 text-xs last:border-b-0"
            >
              <div className="flex items-start gap-2">
                <TrendingDown className="mt-0.5 h-3.5 w-3.5 shrink-0 text-terracotta" />
                <div>
                  <p className="font-semibold text-forest">{s.title}</p>
                  <p className="mt-0.5 leading-relaxed text-slateink-light">{s.description}</p>
                </div>
              </div>
              {s.estimated_savings_inr > 0 && (
                <span className="shrink-0 border border-forest/30 bg-forest/5 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.1em] text-forest">
                  Save ~{formatINR(s.estimated_savings_inr)}
                </span>
              )}
            </div>
          ))}
        </div>
      )}

      <details className="mt-4 border-t editorial-rule pt-3 text-xs text-stone-muted">
        <summary className="cursor-pointer text-[11px] font-semibold uppercase tracking-[0.16em] text-forest hover:text-terracotta">
          View estimate assumptions ({report.assumptions.length})
        </summary>
        <ul className="mt-2.5 list-disc space-y-1 pl-5 leading-relaxed text-slateink-light">
          {report.assumptions.map((a, i) => (
            <li key={i}>{a}</li>
          ))}
        </ul>
      </details>
    </section>
  );
};
