import React from 'react';
import { CloudRain, Sun, Umbrella } from 'lucide-react';
import type { WeatherResponse } from '../types/api';

interface WeatherStripProps {
  weather?: WeatherResponse;
  onAdapt: () => void;
  adapting: boolean;
  adaptMessage?: string | null;
}

export const WeatherStrip: React.FC<WeatherStripProps> = ({
  weather,
  onAdapt,
  adapting,
  adaptMessage,
}) => {
  const hasRainOrHeat = weather?.days?.some((d) => d.is_rainy || d.is_extreme_heat);

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Weather Forecast (Open-Meteo)
          </p>
          {!weather?.available && (
            <p className="mt-1 text-xs text-slate-500">
              {weather?.message ||
                'Live weather is unavailable for these dates (forecast covers up to 16 days ahead).'}
            </p>
          )}
        </div>
        {weather?.available && (
          <button
            type="button"
            onClick={onAdapt}
            disabled={adapting}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-medium transition disabled:opacity-60 ${
              hasRainOrHeat
                ? 'bg-amber-600 text-white hover:bg-amber-700'
                : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
            }`}
          >
            <Umbrella className="h-3.5 w-3.5" />
            {adapting ? 'Adapting...' : 'Adapt for weather'}
          </button>
        )}
      </div>

      {weather?.available && weather.days.length > 0 && (
        <div className="mt-3 flex gap-2.5 overflow-x-auto pb-1">
          {weather.days.map((day) => (
            <div
              key={day.date}
              className={`min-w-[138px] shrink-0 rounded-xl border p-2.5 text-xs ${
                day.is_rainy || day.is_extreme_heat
                  ? 'border-amber-200 bg-amber-50/70'
                  : 'border-slate-200 bg-slate-50/60'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-700">{day.date.slice(5)}</span>
                {day.is_rainy ? (
                  <CloudRain className="h-4 w-4 text-sky-600" />
                ) : (
                  <Sun className="h-4 w-4 text-amber-500" />
                )}
              </div>
              <p className="mt-1 truncate text-slate-600">{day.condition}</p>
              <p className="mt-1 font-medium text-slate-800">
                {day.temp_min_c}° – {day.temp_max_c}°C
              </p>
              <p className="text-[11px] text-slate-500">Rain: {day.rain_probability}%</p>
            </div>
          ))}
        </div>
      )}

      {adaptMessage && (
        <p className="mt-2.5 rounded-lg bg-brand-50 px-3 py-1.5 text-xs font-medium text-brand-700">
          {adaptMessage}
        </p>
      )}
    </div>
  );
};
