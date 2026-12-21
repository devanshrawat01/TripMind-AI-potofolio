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

const COLORS = ['#0F766E', '#0D9488', '#334155', '#64748B', '#F59E0B', '#CBD5E1'];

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
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Budget Estimator (INR)
            </p>
            <EstimateBadge label="All prices are estimates" />
          </div>
          <div className="mt-1.5 flex items-baseline gap-2">
            <span className="text-3xl font-bold tracking-tight text-slate-900">
              {formatINR(report.total_estimated_inr)}
            </span>
            <span className="text-xs text-slate-500">
              ({formatINR(report.per_person_inr)} / person)
            </span>
          </div>
        </div>
        <span
          className={`rounded-full px-3 py-1 text-xs font-semibold ${
            report.within_budget
              ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
              : 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
          }`}
        >
          {report.within_budget
            ? `${formatINR(report.difference_inr)} under budget`
            : `${formatINR(Math.abs(report.difference_inr))} over budget`}
        </span>
      </div>

      {/* Breakdown Chart */}
      <div className="mt-5 h-52 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
            <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#475569' }} axisLine={false} tickLine={false} />
            <YAxis
              tick={{ fontSize: 11, fill: '#64748B' }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v) => `₹${Math.round(v / 1000)}k`}
            />
            <Tooltip
              formatter={(value: number) => [formatINR(value), 'Estimate']}
              contentStyle={{ borderRadius: 12, borderColor: '#E2E8F0', fontSize: 12 }}
            />
            <Bar dataKey="value" radius={[8, 8, 0, 0]}>
              {chartData.map((_, idx) => (
                <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Interactive Live Budget Slider */}
      {onBudgetPreview && (
        <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50/80 p-3.5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-700">
            <span className="flex items-center gap-1.5">
              <SlidersHorizontal className="h-3.5 w-3.5 text-brand-600" />
              Live budget slider
            </span>
            <span className="font-semibold text-brand-700">{formatINR(sliderValue)}</span>
          </div>
          <input
            type="range"
            min={minBudget}
            max={maxBudget}
            step={1000}
            value={sliderValue}
            onChange={(e) => setSliderValue(Number(e.target.value))}
            className="mt-2.5 w-full accent-teal-700"
            aria-label="Adjust target budget in INR"
          />
          <div className="mt-2 flex flex-wrap justify-end gap-2">
            <button
              type="button"
              disabled={updating}
              onClick={() => onBudgetPreview(sliderValue, false)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
            >
              Preview
            </button>
            <button
              type="button"
              disabled={updating}
              onClick={() => onBudgetPreview(sliderValue, true)}
              className="rounded-lg bg-brand-500 px-3 py-1 text-xs font-medium text-white hover:bg-brand-600 disabled:opacity-60"
            >
              {updating ? 'Updating...' : 'Apply target'}
            </button>
          </div>
        </div>
      )}

      {/* Savings Suggestions */}
      {report.suggestions.length > 0 && (
        <div className="mt-5 space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Optimization ideas
          </p>
          {report.suggestions.map((s, idx) => (
            <div
              key={idx}
              className="flex items-start justify-between gap-3 rounded-xl border border-slate-200/80 bg-white px-3.5 py-2.5 text-xs"
            >
              <div className="flex items-start gap-2">
                <TrendingDown className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand-600" />
                <div>
                  <p className="font-semibold text-slate-800">{s.title}</p>
                  <p className="mt-0.5 text-slate-500">{s.description}</p>
                </div>
              </div>
              {s.estimated_savings_inr > 0 && (
                <span className="shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700">
                  Save ~{formatINR(s.estimated_savings_inr)}
                </span>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Transparent Assumptions */}
      <details className="mt-4 text-xs text-slate-500">
        <summary className="cursor-pointer font-medium text-slate-600 hover:text-slate-900">
          View estimate assumptions ({report.assumptions.length})
        </summary>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          {report.assumptions.map((a, i) => (
            <li key={i}>{a}</li>
          ))}
        </ul>
      </details>
    </section>
  );
};
