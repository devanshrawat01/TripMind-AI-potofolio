import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import type { Activity } from '../types/api';
import { formatINR } from '../lib/format';

interface RouteMapProps {
  activities: Activity[];
  dayNumber: number;
}

export const RouteMap: React.FC<RouteMapProps> = ({ activities, dayNumber }) => {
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
    // Clear previous markers & polylines
    map.eachLayer((layer) => {
      if (layer instanceof L.Marker || layer instanceof L.Polyline) {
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

    if (coords.length >= 2) {
      L.polyline(coords, {
        color: '#0F766E',
        weight: 3,
        opacity: 0.8,
        dashArray: '6 8',
      }).addTo(map);
    }

    const bounds = L.latLngBounds(coords);
    map.fitBounds(bounds, { padding: [36, 36], maxZoom: 14 });
  }, [activities, dayNumber]);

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
      <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5 text-xs text-slate-500">
        <span className="font-medium text-slate-700">Day {dayNumber} Route Map (OpenStreetMap)</span>
        <span>{activities.length} stop(s)</span>
      </div>
      <div ref={containerRef} className="h-72 w-full sm:h-80" aria-label={`Map for Day ${dayNumber}`} />
    </div>
  );
};
