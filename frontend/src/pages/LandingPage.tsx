import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, ArrowUpRight, Compass } from 'lucide-react';
import { useAuth } from '../lib/auth';

const COLLECTIONS = [
  {
    name: 'Kyoto',
    region: 'Japan · Issue 04',
    coords: '35.0116° N · 135.7681° E',
    tagline: 'Moss stone paths, cedar silence, and unhurried tea rooms at first light.',
    image: '/images/dest-kyoto.jpg',
    pace: 'relaxed',
    tier: 'mid',
    span: 'md:col-span-5',
    aspect: 'aspect-[3/4]',
  },
  {
    name: 'Amalfi',
    region: 'Southern Italy · Issue 07',
    coords: '40.6340° N · 14.6027° E',
    tagline: 'Limestone terraces above a glass-calm sea before the day begins.',
    image: '/images/dest-amalfi.jpg',
    pace: 'relaxed',
    tier: 'luxury',
    span: 'md:col-span-4 md:mt-14',
    aspect: 'aspect-[3/4]',
  },
  {
    name: 'Goa',
    region: 'Konkan Coast · Issue 09',
    coords: '15.4909° N · 73.8278° E',
    tagline: 'Limewashed Indo-Portuguese courtyards, terracotta roofs, and salt air.',
    image: '/images/dest-goa.jpg',
    pace: 'balanced',
    tier: 'mid',
    span: 'md:col-span-3 md:mt-6',
    aspect: 'aspect-[4/5]',
  },
];

const PRINCIPLES = [
  {
    num: '01',
    title: 'Travel Reality Checker',
    copy: 'Every drafted day is audited deterministically for transit gaps, operating hours, fatigue, and backtracking before it reaches your journal.',
  },
  {
    num: '02',
    title: 'Verified vs AI Badges',
    copy: 'Only real records returned by OpenStreetMap APIs earn the Verified mark. Creative recommendations remain honestly labelled as AI suggested.',
  },
  {
    num: '03',
    title: 'Transparent INR Ledger',
    copy: 'Accommodation, dining, intercity transit, and local rides are itemized as clear estimates with assumptions — never disguised as live quotes.',
  },
  {
    num: '04',
    title: 'Living Weather & Routes',
    copy: 'Real Open-Meteo forecasts adapt rainy days indoors, while OSRM plots genuine road geometry directly on vintage-toned cartography.',
  },
];

export const LandingPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [destination, setDestination] = useState('');
  const [origin, setOrigin] = useState('Delhi');
  const [pace, setPace] = useState('balanced');

  const handleQuickPlan = (e: React.FormEvent) => {
    e.preventDefault();
    const qs = new URLSearchParams();
    if (destination.trim()) qs.set('destination', destination.trim());
    if (origin.trim()) qs.set('origin', origin.trim());
    if (pace) qs.set('pace', pace);
    const target = `/trips/new${qs.toString() ? `?${qs.toString()}` : ''}`;
    navigate(user ? target : '/auth?mode=register');
  };

  return (
    <div className="bg-ivory text-slateink">
      {/* FULL-WIDTH CINEMATIC EDITORIAL HERO */}
      <section className="relative min-h-[82vh] w-full overflow-hidden bg-forest">
        <img
          src="/images/hero-rajasthan.jpg"
          alt="Golden hour sandstone palace arches in Rajasthan"
          className="absolute inset-0 h-full w-full object-cover object-center opacity-85"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-forest/90 via-forest/35 to-forest/25" />

        <div className="relative mx-auto flex min-h-[82vh] max-w-7xl flex-col justify-between px-5 py-10 sm:px-8 lg:px-12 lg:py-14">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-[0.24em] text-ivory/80">
            <span>Volume I · Slow Cartography</span>
            <span className="hidden sm:inline">26.9124° N · 75.7873° E</span>
          </div>

          <div className="max-w-4xl space-y-6 py-12 animate-fade-rise">
            <p className="text-[11px] font-semibold uppercase tracking-[0.26em] text-terracotta-light">
              Curated AI Travel Atelier
            </p>
            <h1 className="font-serif text-5xl font-normal leading-[1.03] tracking-tight text-ivory sm:text-7xl lg:text-[84px]">
              Travel is not a checklist.
              <br />
              <span className="italic text-ivory/95">It’s a feeling.</span>
            </h1>
            <p className="max-w-xl text-sm leading-relaxed text-ivory/85 sm:text-base">
              TRIPMIND composes unhurried, deeply researched itineraries — then audits every mile,
              hour, forecast, and rupee with quiet engineering honesty.
            </p>
            <div className="flex flex-wrap items-center gap-6 pt-2">
              <Link
                to={user ? '/trips/new' : '/auth?mode=register'}
                className="inline-flex items-center gap-3 bg-terracotta px-7 py-3.5 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory transition hover:bg-terracotta-dark"
              >
                Begin your journey
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <a
                href="#collections"
                className="editorial-link text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory/90 hover:text-terracotta-light"
              >
                Explore dispatches
              </a>
            </div>
          </div>

          {/* Editorial AI Trip Search Bar */}
          <form
            onSubmit={handleQuickPlan}
            className="grid border border-ivory/25 bg-paper/95 text-forest shadow-editorial sm:grid-cols-12"
          >
            <div className="border-b editorial-rule px-5 py-4 sm:col-span-4 sm:border-b-0 sm:border-r">
              <label
                htmlFor="hero-dest"
                className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
              >
                Where to
              </label>
              <input
                id="hero-dest"
                type="text"
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
                placeholder="Jaipur, Kyoto, Goa, Shimla..."
                className="mt-1 w-full bg-transparent font-serif text-xl text-forest placeholder:text-stone outline-none"
              />
            </div>

            <div className="border-b editorial-rule px-5 py-4 sm:col-span-3 sm:border-b-0 sm:border-r">
              <label
                htmlFor="hero-origin"
                className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
              >
                Departing from
              </label>
              <input
                id="hero-origin"
                type="text"
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
                className="mt-1 w-full bg-transparent font-serif text-xl text-forest outline-none"
              />
            </div>

            <div className="border-b editorial-rule px-5 py-4 sm:col-span-2 sm:border-b-0 sm:border-r">
              <label
                htmlFor="hero-pace"
                className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
              >
                Rhythm
              </label>
              <select
                id="hero-pace"
                value={pace}
                onChange={(e) => setPace(e.target.value)}
                className="mt-1.5 w-full bg-transparent font-serif text-lg capitalize text-forest outline-none"
              >
                <option value="relaxed">Relaxed</option>
                <option value="balanced">Balanced</option>
                <option value="packed">Packed</option>
              </select>
            </div>

            <button
              type="submit"
              className="flex items-center justify-center gap-2 bg-forest px-5 py-4 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory transition hover:bg-terracotta sm:col-span-3"
            >
              Draft Itinerary
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      </section>

      {/* ASYMMETRICAL MANIFESTO & HONEST ENGINEERING */}
      <section className="mx-auto max-w-7xl px-5 py-20 sm:px-8 lg:px-12 lg:py-28">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          <div className="lg:col-span-5 space-y-6">
            <p className="editorial-kicker text-terracotta">Our Philosophy</p>
            <h2 className="font-serif text-4xl font-normal leading-[1.12] text-forest sm:text-5xl">
              Honest engineering behind <span className="italic">every quiet mile</span>.
            </h2>
            <p className="text-sm leading-relaxed text-slateink-light">
              Most travel tools pile ten landmarks into one exhausting afternoon and disguise guesses
              as prices. TRIPMIND pairs creative Gemini itineraries with deterministic time-fit
              audits, real OpenStreetMap verification, and transparent INR estimates.
            </p>
            <div className="flex items-center gap-3 pt-2 text-[11px] uppercase tracking-[0.2em] text-forest">
              <Compass className="h-4 w-4 text-terracotta" />
              <span>Real road routing · Live atmosphere · Patch editing</span>
            </div>
          </div>

          <div className="lg:col-span-7">
            <div className="relative border border-stone/50 bg-paper p-3 shadow-editorial">
              <img
                src="/images/journal-flatlay.jpg"
                alt="Linen travel journal, brass compass, fountain pen, and vintage topographic map"
                className="aspect-[4/3] w-full object-cover"
              />
              <div className="flex items-center justify-between pt-3 text-[10px] font-medium uppercase tracking-[0.18em] text-stone-muted">
                <span>Fig. 01 — Analog sensibility, modern cartography</span>
                <span>Zero-Cost Stack</span>
              </div>
            </div>
          </div>
        </div>

        {/* Four Editorial Pillars */}
        <div className="mt-20 grid gap-8 border-t editorial-rule pt-12 sm:grid-cols-2 lg:grid-cols-4">
          {PRINCIPLES.map((item) => (
            <div key={item.num} className="space-y-3">
              <span className="font-serif text-3xl italic text-terracotta">{item.num}</span>
              <h3 className="font-serif text-2xl font-medium text-forest">{item.title}</h3>
              <p className="text-xs leading-relaxed text-slateink-light">{item.copy}</p>
            </div>
          ))}
        </div>
      </section>

      {/* FEATURED DESTINATION COLLECTIONS (Asymmetrical Spread) */}
      <section id="collections" className="border-y editorial-rule bg-paper/70 py-20 lg:py-28">
        <div className="mx-auto max-w-7xl px-5 sm:px-8 lg:px-12">
          <div className="mb-14 flex flex-wrap items-end justify-between gap-6 border-b editorial-rule pb-6">
            <div>
              <p className="editorial-kicker text-terracotta">Featured Collections</p>
              <h2 className="mt-2 font-serif text-4xl font-normal text-forest sm:text-5xl">
                Places worth lingering in.
              </h2>
            </div>
            <Link
              to={user ? '/trips/new' : '/auth?mode=register'}
              className="editorial-link text-[11px] font-semibold uppercase tracking-[0.2em] text-forest hover:text-terracotta"
            >
              Commission a custom route
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="grid items-start gap-8 md:grid-cols-12">
            {COLLECTIONS.map((col) => (
              <Link
                key={col.name}
                to={
                  user
                    ? `/trips/new?destination=${encodeURIComponent(col.name)}&pace=${col.pace}&tier=${col.tier}`
                    : '/auth?mode=register'
                }
                className={`group block ${col.span}`}
              >
                <div className="overflow-hidden border border-stone/40 bg-ivory">
                  <img
                    src={col.image}
                    alt={`${col.name} editorial photograph`}
                    className={`${col.aspect} w-full object-cover transition duration-700 group-hover:scale-[1.03]`}
                  />
                </div>
                <div className="mt-4 space-y-1.5">
                  <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-[0.18em] text-stone-muted">
                    <span>{col.region}</span>
                    <span className="hidden lg:inline">{col.coords}</span>
                  </div>
                  <h3 className="flex items-baseline justify-between font-serif text-3xl font-medium text-forest transition group-hover:text-terracotta">
                    <span>{col.name}</span>
                    <ArrowUpRight className="h-4 w-4 text-terracotta transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                  </h3>
                  <p className="text-xs leading-relaxed text-slateink-light">{col.tagline}</p>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* TRAVEL INSPIRATION — FULL-WIDTH HIMALAYA FEATURE */}
      <section className="mx-auto max-w-7xl px-5 py-20 sm:px-8 lg:px-12 lg:py-28">
        <div className="relative overflow-hidden bg-forest">
          <img
            src="/images/dest-himalaya.jpg"
            alt="Misty Himalayan cedar forest and distant peaks at dawn"
            className="h-[460px] w-full object-cover opacity-80 sm:h-[520px]"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-forest/90 via-forest/45 to-transparent" />
          <div className="absolute inset-0 flex flex-col justify-end p-8 sm:p-12 lg:p-16">
            <p className="text-[10px] font-semibold uppercase tracking-[0.26em] text-terracotta-light">
              High Altitude Dispatch · 31.1048° N
            </p>
            <h2 className="mt-3 max-w-2xl font-serif text-4xl font-normal leading-[1.08] text-ivory sm:text-5xl">
              Leave room for the fog to lift, the chai to cool, and the road to surprise you.
            </h2>
            <div className="mt-7">
              <Link
                to={
                  user
                    ? '/trips/new?destination=Shimla&pace=relaxed'
                    : '/auth?mode=register'
                }
                className="inline-flex items-center gap-3 border border-ivory/70 bg-transparent px-7 py-3 text-[11px] font-semibold uppercase tracking-[0.2em] text-ivory transition hover:border-terracotta hover:bg-terracotta"
              >
                Plan a mountain escape
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
