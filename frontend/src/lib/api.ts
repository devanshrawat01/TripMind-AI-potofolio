import type {
  AdaptTripResponse,
  AuthResponse,
  BudgetReport,
  ChecklistItem,
  CompareResponse,
  HiddenGemsResponse,
  ModifyTripResponse,
  PaginatedTrips,
  TripRecord,
  TripRequest,
  User,
  WeatherResponse,
} from '../types/api';

export const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(
  /\/$/,
  ''
);

const TOKEN_KEY = 'tripmind_token';

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore storage errors in private mode
  }
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = 'API_ERROR') {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(
      `Cannot reach the backend server at ${API_BASE_URL}. Make sure FastAPI is running on port 8000.`,
      0,
      'NETWORK_ERROR'
    );
  }
  if (res.status === 204) return undefined as T;

  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }

  if (!res.ok) {
    const errObj = (body as { error?: { code?: string; message?: string } })?.error;
    throw new ApiError(
      errObj?.message || `Request failed with status ${res.status}`,
      res.status,
      errObj?.code || `HTTP_${res.status}`
    );
  }
  return body as T;
}

export const api = {
  health: () => request<{ status: string; llm_provider: string; database: string }>('/api/health'),

  register: (payload: { email: string; password: string; full_name: string }) =>
    request<AuthResponse>('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),

  me: () => request<User>('/api/auth/me'),

  listTrips: (page = 1, pageSize = 12) =>
    request<PaginatedTrips>(`/api/trips?page=${page}&page_size=${pageSize}`),

  createTrip: (payload: TripRequest) =>
    request<TripRecord>('/api/trips', { method: 'POST', body: JSON.stringify(payload) }),

  getTrip: (id: number) => request<TripRecord>(`/api/trips/${id}`),

  duplicateTrip: (id: number) =>
    request<TripRecord>(`/api/trips/${id}/duplicate`, { method: 'POST' }),

  deleteTrip: (id: number) => request<void>(`/api/trips/${id}`, { method: 'DELETE' }),

  modifyTrip: (id: number, instruction: string) =>
    request<ModifyTripResponse>(`/api/trips/${id}/modify`, {
      method: 'POST',
      body: JSON.stringify({ instruction }),
    }),

  getWeather: (id: number) => request<WeatherResponse>(`/api/trips/${id}/weather`),

  getRoadRoute: (id: number, dayNumber: number, profile: 'driving' | 'walking' | 'cycling' = 'driving') =>
    request<import('../types/api').RoadRouteResponse>(
      `/api/trips/${id}/route?day_number=${dayNumber}&profile=${profile}`
    ),

  adaptTrip: (id: number) =>
    request<AdaptTripResponse>(`/api/trips/${id}/adapt`, { method: 'POST' }),

  optimizeRoute: (id: number, dayNumber?: number, apply = true) =>
    request<{
      total_distance_saved_km: number;
      total_time_saved_minutes: number;
      applied: boolean;
      trip?: TripRecord | null;
    }>(`/api/trips/${id}/optimize-route`, {
      method: 'POST',
      body: JSON.stringify({ day_number: dayNumber ?? null, apply }),
    }),

  getHiddenGems: (destination: string, interests: string[]) => {
    const q = new URLSearchParams({
      destination,
      interests: interests.join(',') || 'culture,food',
    });
    return request<HiddenGemsResponse>(`/api/discovery/hidden-gems?${q.toString()}`);
  },

  shareTrip: (id: number) =>
    request<{ share_token: string; share_path: string }>(`/api/trips/${id}/share`, {
      method: 'POST',
    }),

  getSharedTrip: (token: string) =>
    request<{
      title: string;
      destination: string;
      start_date: string;
      end_date: string;
      travelers: number;
      budget_inr: number;
      provider_used: string;
      itinerary_json: TripRecord['itinerary_json'];
      reality_report_json: TripRecord['reality_report_json'];
      budget_report_json: TripRecord['budget_report_json'];
      disclaimer: string;
    }>(`/api/public/trips/${token}`),

  getChecklist: (id: number) => request<ChecklistItem[]>(`/api/trips/${id}/checklist`),

  reoptimizeBudget: (id: number, budget_inr: number, apply = false) =>
    request<BudgetReport>(`/api/trips/${id}/reoptimize-budget`, {
      method: 'POST',
      body: JSON.stringify({ budget_inr, apply }),
    }),

  compareTrips: (trip_id_a: number, trip_id_b: number) =>
    request<CompareResponse>('/api/trips/compare', {
      method: 'POST',
      body: JSON.stringify({ trip_id_a, trip_id_b }),
    }),
};
