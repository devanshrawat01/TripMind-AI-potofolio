import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../lib/auth';
import { ErrorBanner } from '../components/Feedback';

export const AuthPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const mode = params.get('mode') === 'login' ? 'login' : 'register';
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (mode === 'register' && fullName.trim().length < 2) {
      setError('Please enter your name (at least 2 characters).');
      return;
    }
    if (password.length < (mode === 'register' ? 8 : 1)) {
      setError('Password must be at least 8 characters.');
      return;
    }
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email.trim(), password);
      } else {
        await register(email.trim(), password, fullName.trim());
      }
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto grid max-w-5xl overflow-hidden border border-stone/50 bg-paper shadow-editorial md:grid-cols-12">
      {/* Editorial Cover Photo */}
      <div className="relative hidden bg-forest md:col-span-5 md:block">
        <img
          src="/images/dest-kyoto.jpg"
          alt="Quiet morning street in Kyoto"
          className="h-full w-full object-cover opacity-80"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-forest/90 via-forest/25 to-transparent" />
        <div className="absolute inset-x-0 bottom-0 p-8 text-ivory">
          <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-terracotta-light">
            TRIPMIND. Journal
          </p>
          <p className="mt-3 font-serif text-3xl italic leading-snug">
            “Travel is not a checklist. It’s a feeling.”
          </p>
          <p className="mt-3 text-[11px] uppercase tracking-[0.16em] text-ivory/70">
            Kyoto · 35.0116° N
          </p>
        </div>
      </div>

      {/* Form Sheet */}
      <div className="p-8 sm:p-12 md:col-span-7">
        <div className="flex border-b editorial-rule">
          <button
            type="button"
            onClick={() => {
              setError(null);
              setParams({ mode: 'login' });
            }}
            className={`mr-8 border-b-2 pb-3 text-[11px] font-semibold uppercase tracking-[0.2em] transition ${
              mode === 'login'
                ? 'border-terracotta text-forest'
                : 'border-transparent text-stone-muted hover:text-forest'
            }`}
          >
            Log in
          </button>
          <button
            type="button"
            onClick={() => {
              setError(null);
              setParams({ mode: 'register' });
            }}
            className={`border-b-2 pb-3 text-[11px] font-semibold uppercase tracking-[0.2em] transition ${
              mode === 'register'
                ? 'border-terracotta text-forest'
                : 'border-transparent text-stone-muted hover:text-forest'
            }`}
          >
            Create account
          </button>
        </div>

        <h1 className="mt-8 font-serif text-4xl font-normal text-forest">
          {mode === 'login' ? 'Welcome back' : 'Create your free account'}
        </h1>
        <p className="mt-2 text-sm text-slateink-light">
          Save itineraries, track revisions, and share read-only travel dispatches.
        </p>

        {error && (
          <div className="mt-5">
            <ErrorBanner message={error} />
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-7 space-y-6">
          {mode === 'register' && (
            <div>
              <label
                htmlFor="full-name"
                className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
              >
                Full name
              </label>
              <input
                id="full-name"
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Aarav Sharma"
                className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 text-sm text-forest placeholder:text-stone outline-none transition focus:border-terracotta"
              />
            </div>
          )}

          <div>
            <label
              htmlFor="email"
              className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
            >
              Email address
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 text-sm text-forest placeholder:text-stone outline-none transition focus:border-terracotta"
            />
          </div>

          <div>
            <label
              htmlFor="password"
              className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-stone-muted"
            >
              Password
            </label>
            <input
              id="password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === 'register' ? 'At least 8 characters' : 'Your password'}
              className="mt-1.5 w-full border-b border-stone/70 bg-transparent py-2.5 text-sm text-forest placeholder:text-stone outline-none transition focus:border-terracotta"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-forest py-3.5 text-[11px] font-semibold uppercase tracking-[0.22em] text-ivory transition hover:bg-terracotta disabled:opacity-60"
          >
            {submitting
              ? 'Please wait...'
              : mode === 'login'
                ? 'Log in'
                : 'Create free account'}
          </button>
        </form>

        <div className="mt-8 border-t editorial-rule pt-4 text-xs text-stone-muted">
          Demo journal account:{' '}
          <span className="font-mono text-forest">demo@tripmind.ai</span> /{' '}
          <span className="font-mono text-forest">DemoPass123!</span>
        </div>
      </div>
    </div>
  );
};
