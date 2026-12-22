export type BudgetTier = 'budget' | 'mid' | 'luxury';
export type TravelPace = 'relaxed' | 'balanced' | 'packed';
export type DataSource = 'verified' | 'ai_suggested';

export interface TripRequest {
  origin: string;
  destination: string;
  start_date: string;
  end_date: string;
  travelers: number;
  budget_inr: number;
  budget_tier: BudgetTier;
  pace: TravelPace;
  interests: string[];
  accommodation_preference?: string | null;
  transport_preference?: string | null;
  notes?: string | null;
}

export interface Activity {
  id: string;
  name: string;
  category: string;
  description: string;
  start_time: string;
  end_time: string;
  duration_minutes: number;
  estimated_cost_inr: number;
  cost_label: string;
  latitude: number;
  longitude: number;
  is_outdoor: boolean;
  source: DataSource;
  suggested_location?: string | null;
  tips?: string | null;
}

export interface DayPlan {
  day_number: number;
  date: string;
  theme: string;
  activities: Activity[];
  weather_note?: string | null;
  meal_suggestion?: string | null;
  accommodation_suggestion?: string | null;
  travel_suggestion?: string | null;
  travel_notes?: string | null;
}

export interface Itinerary {
  title: string;
  destination: string;
  summary: string;
  days: DayPlan[];
  generated_by: string;
  notice?: string | null;
}

export interface Issue {
  code: string;
  severity: 'info' | 'warning' | 'error';
  day_number?: number | null;
  activity_ids: string[];
  message: string;
  suggestion?: string | null;
}

export interface ReorderSuggestion {
  day_number: number;
  current_order_ids: string[];
  suggested_order_ids: string[];
  distance_saved_km: number;
  time_saved_minutes: number;
}

export interface RealityReport {
  score: number;
  verdict: 'realistic' | 'tight' | 'unrealistic';
  total_distance_km: number;
  total_travel_minutes: number;
  issues: Issue[];
  suggestions: string[];
  reorder_suggestions: ReorderSuggestion[];
  repair_attempted: boolean;
}

export interface BudgetBreakdown {
  accommodation_inr: number;
  food_inr: number;
  intercity_transport_inr: number;
  local_transport_inr: number;
  activities_inr: number;
  buffer_inr: number;
}

export interface BudgetSuggestion {
  title: string;
  description: string;
  estimated_savings_inr: number;
  category: string;
}

export interface BudgetReport {
  currency: string;
  is_estimate: boolean;
  disclaimer: string;
  target_budget_inr: number;
  total_estimated_inr: number;
  per_person_inr: number;
  difference_inr: number;
  within_budget: boolean;
  breakdown: BudgetBreakdown;
  suggestions: BudgetSuggestion[];
  assumptions: string[];
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface TripRecord {
  id: number;
  title: string;
  destination: string;
  start_date: string;
  end_date: string;
  budget_inr: number;
  travelers: number;
  request_json: TripRequest;
  itinerary_json: Itinerary;
  reality_report_json: RealityReport;
  budget_report_json: BudgetReport;
  provider_used: string;
  fallback_message?: string | null;
  share_token?: string | null;
  version_count: number;
  created_at: string;
  updated_at: string;
}

export interface TripSummary {
  id: number;
  title: string;
  destination: string;
  start_date: string;
  end_date: string;
  budget_inr: number;
  travelers: number;
  score: number;
  verdict: string;
  total_estimated_inr: number;
  provider_used: string;
  share_token?: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedTrips {
  items: TripSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface DiffItem {
  op: string;
  day_number: number;
  summary: string;
  activity_name?: string | null;
}

export interface ModifyTripResponse {
  trip: TripRecord;
  assistant_message: string;
  diff: DiffItem[];
  provider_used: string;
  fallback_message?: string | null;
}

export interface WeatherCurrent {
  temperature_c: number;
  wind_speed_kmh: number;
  humidity_pct?: number | null;
  precipitation_mm: number;
  weather_code: number;
  condition: string;
  time?: string | null;
  forecast_type: string;
  source: string;
}

export interface WeatherDay {
  date: string;
  condition: string;
  temp_max_c: number;
  temp_min_c: number;
  rain_probability: number;
  wind_speed_max_kmh?: number | null;
  is_rainy: boolean;
  is_extreme_heat: boolean;
  forecast_type?: string;
  source: string;
}

export interface WeatherResponse {
  available: boolean;
  status?: string;
  source: string;
  timezone?: string | null;
  forecast_type?: string;
  current?: WeatherCurrent | null;
  last_updated?: string | null;
  message?: string | null;
  days: WeatherDay[];
}

export interface RoadRouteResponse {
  day_number: number;
  stop_count?: number;
  status: string;
  available: boolean;
  provider: string;
  profile?: string;
  distance_type: 'road' | 'unavailable';
  distance_km: number | null;
  duration_minutes: number | null;
  geometry: {
    type: 'LineString';
    coordinates: Array<[number, number]>;
  } | null;
  legs: Array<{
    leg_index: number;
    distance_km: number;
    duration_minutes: number;
  }>;
  last_updated?: string;
  message?: string | null;
  attribution?: string;
}

export interface AdaptTripResponse {
  trip: TripRecord;
  weather_available: boolean;
  message: string;
  adaptations: Array<{
    day_number: number;
    date: string;
    reason: string;
    replaced_activity: string;
    suggested_indoor: string;
    source: string;
  }>;
  forecast: WeatherDay[];
}

export interface HiddenGemsResponse {
  destination: string;
  verified_places_status: string;
  verified_places: Array<{
    name: string;
    category: string;
    latitude: number;
    longitude: number;
    is_outdoor: boolean;
    source: DataSource;
  }>;
  ai_hidden_gems: Array<{
    name: string;
    category: string;
    why_special: string;
    best_time: string;
    estimated_cost_inr: number;
    source: DataSource;
  }>;
  alternative_destinations: Array<{
    name: string;
    vibe: string;
    why_consider: string;
    source: DataSource;
  }>;
  provider_used: string;
  fallback_message?: string | null;
}

export interface ChecklistItem {
  id: string;
  category: string;
  label: string;
  reason: string;
  packed: boolean;
}

export interface CompareResponse {
  trip_a: Record<string, string | number | boolean>;
  trip_b: Record<string, string | number | boolean>;
  winners: {
    score: string;
    cost: string;
    travel_time: string;
    distance: string;
  };
  disclaimer: string;
}
