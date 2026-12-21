import React from 'react';
import { BadgeCheck, Sparkles, Info } from 'lucide-react';
import type { DataSource } from '../types/api';

export const SourceBadge: React.FC<{ source: DataSource }> = ({ source }) => {
  if (source === 'verified') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700 ring-1 ring-emerald-200/80">
        <BadgeCheck className="h-3 w-3" />
        Verified (OSM)
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700 ring-1 ring-indigo-200/80">
      <Sparkles className="h-3 w-3" />
      AI suggested
    </span>
  );
};

export const VerdictBadge: React.FC<{ verdict: string }> = ({ verdict }) => {
  const styles: Record<string, string> = {
    realistic: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
    tight: 'bg-amber-50 text-amber-800 ring-amber-200',
    unrealistic: 'bg-rose-50 text-rose-700 ring-rose-200',
  };
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ring-1 ${
        styles[verdict] || styles.realistic
      }`}
    >
      {verdict}
    </span>
  );
};

export const EstimateBadge: React.FC<{ label?: string }> = ({ label = 'estimate' }) => (
  <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-800 ring-1 ring-amber-200/80">
    <Info className="h-3 w-3" />
    {label}
  </span>
);
