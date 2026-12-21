import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import type { Activity, RoadRouteResponse } from '../types/api';
import { formatINR } from '../lib/format';

interface RouteMapProps {
  activities: Activity[];
  dayNumber: number;
  roadRoute?: RoadRouteResponse;
  routeLoading?: boolean;
}

export const RouteMap: React.FC<RouteMapProps> = ({
  activities,
  dayNumber,
  roadRoute,
  routeLoading = false,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!containerRef.current || activities.length === 0) return;

    if (!mapRef.current) {
      mapRef.current = L.map(containerRef.current, {
        scrollWheelZoom: false,
      });
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 18,
      }).addTo(mapRef.current);
    }

    const map = mapRef.current;
    // Clear previous markers, polylines & GeoJSON route layers
    map.eachLayer((layer) => {
      if (layer instanceof L.Marker || layer instanceof L.Polyline || layer instanceof L.GeoJSON) {
        map.removeLayer(layer);
      }
    });

    const coords: L.LatLngExpression[] = [];
    activities.forEach((act, idx) => {
      const point: L.LatLngExpression = [act.latitude, act.longitude];
      coords.push(point);
      const icon = L.divIcon({
        className: '',
        html: `<div class="tripmind-marker" style="width:28px;height:28px;">${idx + 1}</div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14],
      });
      L.marker(point, { icon })
        .bindPopup(
          `<div style="min-width:160px">
            <strong>${idx + 1}. ${act.name}</strong><br/>
            <span style="color:#475569">${act.start_time}–${act.end_time}</span><br/>
            <span style="color:#0f766e">Est. ${formatINR(act.estimated_cost_inr)}</span>
          </div>`
        )
        .addTo(map);
    });

    let bounds = L.latLngBounds(coords);
    if (roadRoute?.available && roadRoute.geometry?.coordinates?.length) {
      const geoLayer = L.geoJSON(
        {
          type: 'Feature',
          geometry: roadRoute.geometry,
          properties: {},
        } as GeoJSON.Feature,
        {
          style: {
            color: '#0F766E',
            weight: 4,
            opacity: 0.9,
          },
        }
      ).addTo(map);
      const geoBounds = geoLayer.getBounds();
      if (geoBounds.isValid()) {
        bounds = bounds.extend(geoBounds);
      }
    } else if (coords.length >= 2) {
      // Honest visual distinction: dashed line indicates straight connector, NOT a road route
      L.polyline(coords, {
        color: '#64748B',
        weight: 2.5,
        opacity: 0.7,
        dashArray: '6 8',
      }).addTo(map);
    }

    map.fitBounds(bounds, { padding: [36, 36], maxZoom: 14 });
  }, [activities, dayNumber, roadRoute]);

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  if (activities.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white text-sm text-slate-500">
        No stops on Day {dayNumber} to map yet.
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-2.5 text-xs text-slate-500">
        <div className="flex items-center gap-2">
          <span className="font-medium text-slate-700">Day {dayNumber} Route Map (OSM)</span>
          {routeLoading ? (
            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600">
              Loading road route...
            </span>
          ) : roadRoute?.available && roadRoute.distance_km !== null ? (
            <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 ring-1 ring-emerald-200">
              Road route (OSRM): {roadRoute.distance_km.toFixed(1)} km · ~{roadRoute.duration_minutes} min
            </span>
          ) : (
            <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-800 ring-1 ring-amber-200">
              Road route unavailable (straight connector shown)
            </span>
          )}
        </div>
        <span>{activities.length} stop(s)</span>
      </div>
      <div
        ref={containerRef}
        className="h-72 w-full sm:h-80"
        aria-label={`Map for Day ${dayNumber}`}
      />
      {!routeLoading && roadRoute && !roadRoute.available && roadRoute.message && (
        <p className="border-t border-slate-100 bg-amber-50/60 px-4 py-1.5 text-[11px] text-amber-900">
          {roadRoute.message}
        </p>
      )}
    </div>
  );
};
