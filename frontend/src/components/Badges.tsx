import React from 'react';
import { Check, Info, Sparkles } from 'lucide-react';
import type { DataSource } from '../types/api';

export const SourceBadge: React.FC<{ source: DataSource }> = ({ source }) => {
  if (source === 'verified') {
    return (
      <span className="inline-flex items-center gap-1 border border-forest/35 bg-forest/5 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-forest">
        <Check className="h-2.5 w-2.5" />
        Verified (OSM)
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 border border-terracotta/40 bg-terracotta/5 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-terracotta-dark">
      <Sparkles className="h-2.5 w-2.5" />
      AI suggested
    </span>
  );
};

export const VerdictBadge: React.FC<{ verdict: string }> = ({ verdict }) => {
  const styles: Record<string, string> = {
    realistic: 'border-forest/40 bg-forest/10 text-forest',
    tight: 'border-terracotta/45 bg-terracotta/10 text-terracotta-dark',
    unrealistic: 'border-[#8A3B2B]/45 bg-[#8A3B2B]/10 text-[#6E2D20]',
  };
  return (
    <span
      className={`inline-flex items-center border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-[0.18em] ${
        styles[verdict] || styles.realistic
      }`}
    >
      {verdict}
    </span>
  );
};

export const EstimateBadge: React.FC<{ label?: string }> = ({ label = 'estimate' }) => (
  <span className="inline-flex items-center gap-1 border border-stone/60 bg-ivory/70 px-2 py-0.5 text-[10px] font-medium uppercase tracking-[0.14em] text-stone-muted">
    <Info className="h-2.5 w-2.5" />
    {label}
  </span>
);
