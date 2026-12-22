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
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border editorial-rule bg-paper p-5">
        <div>
          <p className="editorial-kicker">Field Dispatch Preparation</p>
          <h3 className="mt-1 font-serif text-2xl font-medium text-forest">
            Packing &amp; Travel Ledger
          </h3>
          <p className="mt-1 text-xs text-slateink-light">
            Derived from your itinerary categories and forecast weather (saved offline locally).
          </p>
        </div>
        <span className="border border-forest/35 bg-ivory px-4 py-1.5 font-serif text-lg font-medium text-forest">
          {doneCount} / {items.length} <span className="italic text-stone-muted">packed</span>
        </span>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {Object.entries(grouped).map(([category, list]) => (
          <div key={category} className="border editorial-rule bg-paper p-5">
            <h4 className="editorial-kicker mb-3 border-b editorial-rule pb-2 text-forest">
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
                    className="flex w-full items-start gap-3 px-1.5 py-2 text-left transition hover:bg-ivory/70"
                  >
                    {isDone ? (
                      <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-terracotta" />
                    ) : (
                      <Square className="mt-0.5 h-4 w-4 shrink-0 text-stone" />
                    )}
                    <div>
                      <p
                        className={`text-sm font-medium ${
                          isDone ? 'text-stone-muted line-through' : 'text-forest'
                        }`}
                      >
                        {item.label}
                      </p>
                      <p className="mt-0.5 text-[11px] leading-relaxed text-slateink-light">
                        {item.reason}
                      </p>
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
