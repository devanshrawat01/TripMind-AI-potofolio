import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Compass, LogOut, Plus, Scale } from 'lucide-react';
import { useAuth } from '../lib/auth';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen flex flex-col bg-mist text-ink">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <Link to={user ? '/dashboard' : '/'} className="flex items-center gap-2.5 group">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500 text-white shadow-sm transition group-hover:bg-brand-600">
              <Compass className="h-5 w-5" />
            </span>
            <div className="leading-tight">
              <span className="block text-base font-semibold tracking-tight text-slate-900">
                TripMind <span className="text-brand-600">AI</span>
              </span>
              <span className="hidden text-[11px] text-slate-500 sm:block">
                Realistic plans · Honest estimates
              </span>
            </div>
          </Link>

          <nav className="flex items-center gap-2 sm:gap-3">
            {user ? (
              <>
                <Link
                  to="/dashboard"
                  className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                    location.pathname === '/dashboard'
                      ? 'bg-brand-50 text-brand-700'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`}
                >
                  Trips
                </Link>
                <Link
                  to="/compare"
                  className={`hidden items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition sm:inline-flex ${
                    location.pathname === '/compare'
                      ? 'bg-brand-50 text-brand-700'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`}
                >
                  <Scale className="h-4 w-4" />
                  Compare
                </Link>
                <Link
                  to="/trips/new"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-brand-500 px-3.5 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-600"
                >
                  <Plus className="h-4 w-4" />
                  <span className="hidden sm:inline">New Trip</span>
                </Link>
                <button
                  onClick={handleLogout}
                  title="Log out"
                  aria-label="Log out"
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-sm text-slate-600 transition hover:bg-slate-50 hover:text-slate-900"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/auth?mode=login"
                  className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                >
                  Log in
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="rounded-xl bg-brand-500 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-brand-600"
                >
                  Get started
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 sm:py-8">{children}</main>

      <footer className="border-t border-slate-200/70 bg-white/70">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 py-5 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>TripMind AI · Built with free open-source tools (FastAPI, React, Leaflet, Open-Meteo, OSM).</p>
          <p>All costs are INR estimates only. Verify timings & quotes before booking.</p>
        </div>
      </footer>
    </div>
  );
};
