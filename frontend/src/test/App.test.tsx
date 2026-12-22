import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '../lib/auth';
import { LandingPage } from '../pages/LandingPage';
import { AuthPage } from '../pages/AuthPage';
import { SourceBadge, EstimateBadge } from '../components/Badges';
import { RealityPanel } from '../components/RealityPanel';
import { CompanionPanel } from '../components/CompanionPanel';

function renderWithProviders(ui: React.ReactNode, initialPath = '/') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialPath]}>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe('TripMind AI key UI flows', () => {
  it('renders editorial TRIPMIND Landing page value proposition', () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByText(/Travel is not a checklist/i)).toBeInTheDocument();
    expect(screen.getByText(/Travel Reality Checker/i)).toBeInTheDocument();
    expect(screen.getByText(/Verified vs AI Badges/i)).toBeInTheDocument();
    expect(screen.getByText(/Featured Collections/i)).toBeInTheDocument();
  });

  it('shows honest Verified vs AI and Estimate badges', () => {
    render(
      <div>
        <SourceBadge source="verified" />
        <SourceBadge source="ai_suggested" />
        <EstimateBadge />
      </div>
    );
    expect(screen.getByText(/Verified \(OSM\)/i)).toBeInTheDocument();
    expect(screen.getByText(/AI suggested/i)).toBeInTheDocument();
    expect(screen.getByText(/estimate/i)).toBeInTheDocument();
  });

  it('renders Auth page and switches between Login and Register tabs', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AuthPage />, '/auth?mode=login');
    expect(screen.getByText(/Welcome back/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Create account/i }));
    expect(screen.getByText(/Create your free account/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Full name/i)).toBeInTheDocument();
  });

  it('renders RealityPanel and triggers apply suggestion', async () => {
    const user = userEvent.setup();
    const onReorder = vi.fn();
    render(
      <RealityPanel
        report={{
          score: 72,
          verdict: 'tight',
          total_distance_km: 18.5,
          total_travel_minutes: 62,
          repair_attempted: true,
          issues: [
            {
              code: 'ROUTE_BACKTRACKING',
              severity: 'warning',
              day_number: 1,
              activity_ids: ['a1', 'a2', 'a3'],
              message: 'Day 1 backtracks',
              suggestion: 'Apply suggested route order',
            },
          ],
          suggestions: ['Apply suggested route order'],
          reorder_suggestions: [
            {
              day_number: 1,
              current_order_ids: ['a1', 'a2', 'a3'],
              suggested_order_ids: ['a1', 'a3', 'a2'],
              distance_saved_km: 6.4,
              time_saved_minutes: 22,
            },
          ],
        }}
        onApplyReorder={onReorder}
      />
    );
    expect(screen.getByText('72')).toBeInTheDocument();
    expect(screen.getByText(/Auto-repair pass was attempted/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Apply suggestion/i }));
    expect(onReorder).toHaveBeenCalledTimes(1);
  });

  it('submits Companion instruction and renders diff output', async () => {
    const user = userEvent.setup();
    const sendFn = vi.fn().mockResolvedValue({
      assistant_message: '[MOCK] Added street food cafe',
      diff: [{ op: 'add', day_number: 1, summary: "Added 'Cafe' to Day 1." }],
    });
    render(<CompanionPanel onSendInstruction={sendFn} sending={false} />);

    const input = screen.getByPlaceholderText(/Add a sunset viewpoint/i);
    await user.type(input, 'Add a cafe on day 1');
    await user.click(screen.getByRole('button', { name: /Apply/i }));

    expect(sendFn).toHaveBeenCalledWith('Add a cafe on day 1');
    expect(await screen.findByText(/Applied diff/i)).toBeInTheDocument();
    expect(screen.getByText(/\[ADD\]/)).toBeInTheDocument();
  });
});
