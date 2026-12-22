import React from 'react';
import { CloudRain, Sun, Umbrella, Wind } from 'lucide-react';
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
  const updatedTime = weather?.last_updated
    ? new Date(weather.last_updated).toLocaleTimeString('en-IN', {
        hour: '2-digit',
        minute: '2-digit',
      })
    : null;

  return (
    <div className="border-y editorial-rule bg-paper px-5 py-4 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-3">
            <p className="editorial-kicker">Atmosphere · Open-Meteo</p>
            {updatedTime && (
              <span className="text-[10px] uppercase tracking-[0.16em] text-stone-muted">
                Updated {updatedTime}
              </span>
            )}
            {weather?.status === 'partial' && (
              <span className="border border-terracotta/45 bg-terracotta/10 px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-terracotta-dark">
                Partial forecast
              </span>
            )}
          </div>
          {weather?.current && (
            <p className="mt-1.5 font-serif text-lg text-forest">
              <span className="italic text-stone-muted">Currently</span>{' '}
              <span className="font-semibold">{weather.current.temperature_c}°C</span> ·{' '}
              {weather.current.condition}
              <span className="ml-2 font-sans text-xs text-slateink-light">
                Wind {weather.current.wind_speed_kmh} km/h
                {typeof weather.current.humidity_pct === 'number'
                  ? ` · Humidity ${weather.current.humidity_pct}%`
                  : ''}
              </span>
            </p>
          )}
          {!weather?.available && (
            <p className="mt-1 text-xs italic text-stone-muted">
              {weather?.message ||
                'Live forecast is unavailable for these dates (Open-Meteo covers up to 16 days ahead).'}
            </p>
          )}
          {weather?.available && weather.message && (
            <p className="mt-1 text-[11px] text-terracotta-dark">{weather.message}</p>
          )}
        </div>
        {weather?.available && (
          <button
            type="button"
            onClick={onAdapt}
            disabled={adapting}
            className={`inline-flex items-center gap-2 px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] transition disabled:opacity-60 ${
              hasRainOrHeat
                ? 'bg-terracotta text-ivory hover:bg-terracotta-dark'
                : 'border border-forest/35 bg-transparent text-forest hover:bg-forest hover:text-ivory'
            }`}
          >
            <Umbrella className="h-3.5 w-3.5" />
            {adapting ? 'Adapting...' : 'Adapt for weather'}
          </button>
        )}
      </div>

      {weather?.available && weather.days.length > 0 && (
        <div className="no-scrollbar mt-4 flex gap-3 overflow-x-auto pb-1">
          {weather.days.map((day) => (
            <div
              key={day.date}
              className={`min-w-[144px] shrink-0 border p-3 text-xs ${
                day.is_rainy || day.is_extreme_heat
                  ? 'border-terracotta/50 bg-terracotta/10'
                  : 'border-stone/40 bg-ivory/70'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-forest">
                  {day.date.slice(5)}
                </span>
                {day.is_rainy ? (
                  <CloudRain className="h-3.5 w-3.5 text-slateink" />
                ) : (
                  <Sun className="h-3.5 w-3.5 text-terracotta" />
                )}
              </div>
              <p className="mt-1 truncate text-[11px] italic text-slateink-light">
                {day.condition}
              </p>
              <p className="mt-1.5 font-serif text-lg font-medium leading-none text-forest">
                {day.temp_min_c}° – {day.temp_max_c}°
              </p>
              <div className="mt-2 flex items-center justify-between text-[10px] uppercase tracking-[0.1em] text-stone-muted">
                <span>Rain {day.rain_probability}%</span>
                {typeof day.wind_speed_max_kmh === 'number' && (
                  <span className="inline-flex items-center gap-0.5">
                    <Wind className="h-2.5 w-2.5" />
                    {day.wind_speed_max_kmh}
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {adaptMessage && (
        <p className="mt-3 border-l-2 border-forest bg-ivory px-3.5 py-2 text-xs text-forest">
          {adaptMessage}
        </p>
      )}
    </div>
  );
};
