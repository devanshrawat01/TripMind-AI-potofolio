import React from 'react';
import { AlertCircle, Compass } from 'lucide-react';

export const LoadingSkeleton: React.FC<{ rows?: number }> = ({ rows = 3 }) => (
  <div className="space-y-4 animate-pulse" aria-busy="true" aria-label="Loading content">
    {Array.from({ length: rows }).map((_, i) => (
      <div key={i} className="border editorial-rule bg-paper p-6">
        <div className="h-4 w-1/4 bg-stone/30" />
        <div className="mt-4 h-3 w-3/4 bg-stone/20" />
        <div className="mt-2 h-3 w-1/2 bg-stone/15" />
      </div>
    ))}
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="flex flex-col items-center justify-center border border-dashed border-stone/70 bg-paper px-6 py-16 text-center">
    <div className="flex h-12 w-12 items-center justify-center border border-forest/25 bg-ivory text-forest">
      <Compass className="h-5 w-5 stroke-[1.5]" />
    </div>
    <h3 className="mt-5 font-serif text-2xl font-medium text-forest">{title}</h3>
    <p className="mt-2 max-w-md text-sm leading-relaxed text-slateink-light">{description}</p>
    {action && <div className="mt-7">{action}</div>}
  </div>
);

export const ErrorBanner: React.FC<{ message: string; tone?: 'error' | 'warn' }> = ({
  message,
  tone = 'error',
}) => {
  const cls =
    tone === 'warn'
      ? 'border-terracotta/50 bg-terracotta/10 text-forest'
      : 'border-[#8A3B2B]/50 bg-[#8A3B2B]/10 text-[#6E2D20]';
  return (
    <div
      role="alert"
      className={`flex items-start gap-3 border-l-2 border px-4 py-3 text-sm ${cls}`}
    >
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
      <span className="leading-relaxed">{message}</span>
    </div>
  );
};
