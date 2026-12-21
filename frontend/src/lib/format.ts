export function formatINR(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number.isFinite(amount) ? amount : 0);
}

export function formatShortDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}

const GRADIENTS = [
  'from-teal-700 via-teal-600 to-emerald-500',
  'from-slate-800 via-slate-700 to-teal-700',
  'from-cyan-800 via-teal-700 to-sky-600',
  'from-amber-700 via-orange-600 to-rose-600',
  'from-indigo-800 via-slate-700 to-teal-700',
  'from-emerald-800 via-teal-700 to-cyan-600',
];

export function destinationGradient(name: string): string {
  let hash = 0;
  for (let i = 0; i < name.length; i += 1) {
    hash = (hash * 31 + name.charCodeAt(i)) % GRADIENTS.length;
  }
  return GRADIENTS[Math.abs(hash)];
}
