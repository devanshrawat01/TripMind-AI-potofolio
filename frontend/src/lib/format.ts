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

export function formatDayMonth(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
}

const EDITORIAL_PHOTOS = [
  '/images/hero-rajasthan.jpg',
  '/images/dest-kyoto.jpg',
  '/images/dest-goa.jpg',
  '/images/dest-amalfi.jpg',
  '/images/dest-himalaya.jpg',
  '/images/journal-flatlay.jpg',
];

export function destinationPhoto(name: string): string {
  const n = name.toLowerCase();
  if (/jaipur|udaipur|jodhpur|rajasthan|agra|jaisalmer|pushkar|varanasi|hampi|delhi|palace|heritage/.test(n)) {
    return '/images/hero-rajasthan.jpg';
  }
  if (/kyoto|tokyo|japan|osaka|nara|forest|bamboo|temple|shrine|korea|seoul/.test(n)) {
    return '/images/dest-kyoto.jpg';
  }
  if (/goa|kochi|kerala|pondicherry|puducherry|mumbai|alibaug|gokarna|beach|courtyard|lisbon|portugal/.test(n)) {
    return '/images/dest-goa.jpg';
  }
  if (/amalfi|italy|rome|cinque|greece|santorini|nice|coast|mediterranean|bali|spain|mallorca/.test(n)) {
    return '/images/dest-amalfi.jpg';
  }
  if (/shimla|manali|leh|ladakh|rishikesh|darjeeling|munnar|ooty|kashmir|mussoorie|alps|swiss|himalaya|mountain/.test(n)) {
    return '/images/dest-himalaya.jpg';
  }
  let hash = 0;
  for (let i = 0; i < n.length; i += 1) {
    hash = (hash * 31 + n.charCodeAt(i)) % EDITORIAL_PHOTOS.length;
  }
  return EDITORIAL_PHOTOS[Math.abs(hash)];
}

export function destinationCoordinatesCaption(name: string): string {
  const n = name.toLowerCase();
  if (n.includes('jaipur')) return '26.9124° N · 75.7873° E';
  if (n.includes('goa')) return '15.4909° N · 73.8278° E';
  if (n.includes('shimla')) return '31.1048° N · 77.1734° E';
  if (n.includes('manali')) return '32.2396° N · 77.1887° E';
  if (n.includes('udaipur')) return '24.5854° N · 73.7125° E';
  if (n.includes('kyoto')) return '35.0116° N · 135.7681° E';
  if (n.includes('tokyo')) return '35.6762° N · 139.6503° E';
  if (n.includes('amalfi')) return '40.6340° N · 14.6027° E';
  if (n.includes('rishikesh')) return '30.0869° N · 78.2676° E';
  if (n.includes('kochi')) return '9.9312° N · 76.2673° E';
  return 'FIELD DISPATCH · CURATED ROUTE';
}

export function destinationGradient(name: string): string {
  const n = name.toLowerCase();
  if (/goa|kochi|amalfi|coast/.test(n)) return 'from-[#263C32] to-[#303B40]';
  if (/jaipur|udaipur|rajasthan|jodhpur/.test(n)) return 'from-[#5A3928] to-[#263C32]';
  return 'from-[#263C32] to-[#1B2B24]';
}
