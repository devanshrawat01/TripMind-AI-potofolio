import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut } from 'lucide-react';
import { useAuth } from '../lib/auth';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const isHome = location.pathname === '/';

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen flex flex-col bg-ivory text-slateink">
      {/* Editorial Masthead */}
      <header className="sticky top-0 z-30 border-b editorial-rule bg-ivory/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8 lg:px-12">
          <Link to={user ? '/dashboard' : '/'} className="group flex items-baseline gap-2.5">
            <span className="font-serif text-[26px] font-semibold tracking-[0.14em] text-forest transition-colors group-hover:text-terracotta">
              TRIPMIND<span className="text-terracotta">.</span>
            </span>
            <span className="hidden text-[10px] font-medium uppercase tracking-[0.22em] text-stone-muted md:inline">
              No. 01 · Field Journal
            </span>
          </Link>

          <nav className="flex items-center gap-5 sm:gap-7">
            {user ? (
              <>
                <Link
                  to="/dashboard"
                  className={`editorial-link text-[11px] font-semibold uppercase tracking-[0.18em] transition ${
                    location.pathname === '/dashboard'
                      ? 'text-terracotta'
                      : 'text-forest hover:text-terracotta'
                  }`}
                >
                  Journal
                </Link>
                <Link
                  to="/compare"
                  className={`editorial-link hidden text-[11px] font-semibold uppercase tracking-[0.18em] transition sm:inline-flex ${
                    location.pathname === '/compare'
                      ? 'text-terracotta'
                      : 'text-forest hover:text-terracotta'
                  }`}
                >
                  Compare
                </Link>
                <Link
                  to="/trips/new"
                  className="bg-forest px-4 py-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-ivory transition hover:bg-terracotta"
                >
                  New Journey
                </Link>
                <button
                  onClick={handleLogout}
                  title="Log out"
                  aria-label="Log out"
                  className="inline-flex items-center gap-1.5 border border-stone/50 px-2.5 py-2 text-forest transition hover:border-forest hover:bg-forest hover:text-ivory"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/auth?mode=login"
                  className="editorial-link text-[11px] font-semibold uppercase tracking-[0.18em] text-forest transition hover:text-terracotta"
                >
                  Sign In
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="bg-forest px-4 py-2.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-ivory transition hover:bg-terracotta"
                >
                  Plan a Journey
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main
        className={
          isHome
            ? 'w-full flex-1'
            : 'mx-auto w-full max-w-7xl flex-1 px-5 py-8 sm:px-8 sm:py-12 lg:px-12'
        }
      >
        {children}
      </main>

      {/* Deep Forest Editorial Footer */}
      <footer className="mt-16 border-t border-forest/20 bg-forest text-ivory">
        <div className="mx-auto max-w-7xl px-5 py-14 sm:px-8 lg:px-12">
          <div className="grid gap-10 border-b border-ivory/15 pb-12 md:grid-cols-12">
            <div className="md:col-span-6 space-y-4">
              <p className="font-serif text-4xl font-medium tracking-[0.12em] text-ivory sm:text-5xl">
                TRIPMIND<span className="text-terracotta">.</span>
              </p>
              <p className="font-serif text-xl italic text-ivory/80">
                “Travel is not a checklist. It’s a feeling.”
              </p>
              <p className="max-w-md text-xs leading-relaxed text-ivory/65">
                An editorial travel planner uniting Gemini AI narratives with deterministic
                travel-time audits, live Open-Meteo forecasts, OpenStreetMap discovery, and genuine
                OSRM road geometry.
              </p>
            </div>

            <div className="md:col-span-3 space-y-3">
              <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-stone-light">
                Navigation
              </p>
              <ul className="space-y-2 text-sm text-ivory/80">
                <li>
                  <Link to="/" className="editorial-link hover:text-terracotta-light">
                    Cover &amp; Dispatches
                  </Link>
                </li>
                <li>
                  <Link
                    to={user ? '/trips/new' : '/auth?mode=register'}
                    className="editorial-link hover:text-terracotta-light"
                  >
                    Commission a Trip
                  </Link>
                </li>
                <li>
                  <Link
                    to={user ? '/dashboard' : '/auth?mode=login'}
                    className="editorial-link hover:text-terracotta-light"
                  >
                    Saved Journeys
                  </Link>
                </li>
              </ul>
            </div>

            <div className="md:col-span-3 space-y-3">
              <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-stone-light">
                Editorial Honesty
              </p>
              <p className="text-xs leading-relaxed text-ivory/70">
                All budgets are INR estimates, never live quotes. Only OpenStreetMap API records
                carry the <span className="text-ivory">Verified</span> mark.
              </p>
              <p className="pt-2 text-[11px] uppercase tracking-[0.18em] text-stone-light">
                Zero-Cost · Open Cartography
              </p>
            </div>
          </div>

          <div className="mt-6 flex flex-col gap-2 text-[11px] tracking-[0.06em] text-ivory/55 sm:flex-row sm:items-center sm:justify-between">
            <span>© {new Date().getFullYear()} TRIPMIND. Travel Journal &amp; Route Atelier.</span>
            <span>Maps © OpenStreetMap · Routing © OSRM · Weather © Open-Meteo</span>
          </div>
        </div>
      </footer>
    </div>
  );
};
