import React, { useEffect, useState } from 'react';
import { CheckSquare, Square } from 'lucide-react';
import type { ChecklistItem } from '../types/api';
import { LoadingSkeleton } from './Feedback';

interface ChecklistTabProps {
  tripId: number;
  items?: ChecklistItem[];
  isLoading: boolean;
}

export const ChecklistTab: React.FC<ChecklistTabProps> = ({ tripId, items, isLoading }) => {
  const storageKey = `tripmind_packed_${tripId}`;
  const [packed, setPacked] = useState<Record<string, boolean>>(() => {
    try {
      const saved = localStorage.getItem(storageKey);
      return saved ? (JSON.parse(saved) as Record<string, boolean>) : {};
    } catch {
      return {};
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(storageKey, JSON.stringify(packed));
    } catch {
      // ignore
    }
  }, [packed, storageKey]);

  if (isLoading) return <LoadingSkeleton rows={2} />;
  if (!items || items.length === 0) return null;

  const grouped = items.reduce<Record<string, ChecklistItem[]>>((acc, item) => {
    (acc[item.category] ||= []).push(item);
    return acc;
  }, {});

  const doneCount = items.filter((i) => packed[i.id]).length;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">Smart Packing Checklist</h3>
          <p className="text-xs text-slate-500">
            Generated from your itinerary categories and weather forecast (saved locally offline).
          </p>
        </div>
        <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
          {doneCount} / {items.length} packed
        </span>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {Object.entries(grouped).map(([category, list]) => (
          <div
            key={category}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card"
          >
            <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              {category}
            </h4>
            <div className="space-y-2">
              {list.map((item) => {
                const isDone = Boolean(packed[item.id]);
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setPacked((p) => ({ ...p, [item.id]: !p[item.id] }))}
                    className="flex w-full items-start gap-2.5 rounded-xl px-2 py-1.5 text-left transition hover:bg-slate-50"
                  >
                    {isDone ? (
                      <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                    ) : (
                      <Square className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                    )}
                    <div>
                      <p
                        className={`text-sm font-medium ${
                          isDone ? 'text-slate-400 line-through' : 'text-slate-800'
                        }`}
                      >
                        {item.label}
                      </p>
                      <p className="text-[11px] text-slate-500">{item.reason}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
