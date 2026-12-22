import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import { Compass } from 'lucide-react';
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
        html: `<div class="tripmind-marker ${idx === 0 ? 'tripmind-marker--first' : ''}" style="width:30px;height:30px;">${idx + 1}</div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15],
      });
      L.marker(point, { icon })
        .bindPopup(
          `<div style="min-width:170px;font-family:'Plus Jakarta Sans',sans-serif">
            <div style="font-size:10px;letter-spacing:0.16em;text-transform:uppercase;color:#B96F48;margin-bottom:2px">Stop 0${idx + 1}</div>
            <strong style="font-family:'Cormorant Garamond',serif;font-size:17px;color:#263C32">${act.name}</strong><br/>
            <span style="color:#526066;font-size:11px">${act.start_time}–${act.end_time}</span><br/>
            <span style="color:#263C32;font-size:11px;font-weight:600">Est. ${formatINR(act.estimated_cost_inr)}</span>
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
            color: '#B96F48',
            weight: 3.5,
            opacity: 0.92,
          },
        }
      ).addTo(map);
      const geoBounds = geoLayer.getBounds();
      if (geoBounds.isValid()) {
        bounds = bounds.extend(geoBounds);
      }
    } else if (coords.length >= 2) {
      L.polyline(coords, {
        color: '#263C32',
        weight: 2,
        opacity: 0.55,
        dashArray: '5 8',
      }).addTo(map);
    }

    map.fitBounds(bounds, { padding: [38, 38], maxZoom: 14 });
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
      <div className="flex h-64 items-center justify-center border border-dashed border-stone/60 bg-paper text-sm italic text-stone-muted">
        No stops charted for Day {dayNumber} yet.
      </div>
    );
  }

  const first = activities[0];
  return (
    <div className="border border-stone/60 bg-paper p-2 shadow-editorial">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b editorial-rule px-3 py-2.5 text-[11px]">
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="inline-flex items-center gap-1.5 font-semibold uppercase tracking-[0.18em] text-forest">
            <Compass className="h-3.5 w-3.5 text-terracotta" />
            Plate {String(dayNumber).padStart(2, '0')} · Cartography
          </span>
          <span className="hidden text-[10px] tracking-[0.12em] text-stone-muted sm:inline">
            {first.latitude.toFixed(3)}°N, {first.longitude.toFixed(3)}°E
          </span>
        </div>
        {routeLoading ? (
          <span className="text-[10px] uppercase tracking-[0.14em] text-stone-muted">
            Charting road route...
          </span>
        ) : roadRoute?.available && roadRoute.distance_km !== null ? (
          <span className="border border-forest/30 bg-forest/5 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-forest">
            Road route (OSRM): {roadRoute.distance_km.toFixed(1)} km · ~{roadRoute.duration_minutes}{' '}
            min
          </span>
        ) : (
          <span className="border border-terracotta/45 bg-terracotta/10 px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-[0.12em] text-terracotta-dark">
            Road route unavailable (straight connector shown)
          </span>
        )}
      </div>

      <div
        ref={containerRef}
        className="h-72 w-full sm:h-80"
        aria-label={`Map for Day ${dayNumber}`}
      />

      <div className="flex items-center justify-between border-t editorial-rule px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-stone-muted">
        <span>{activities.length} pinned stop(s)</span>
        <span>OpenStreetMap · Vintage Tone</span>
      </div>
      {!routeLoading && roadRoute && !roadRoute.available && roadRoute.message && (
        <p className="border-t editorial-rule bg-terracotta/10 px-3 py-2 text-[11px] text-forest">
          {roadRoute.message}
        </p>
      )}
    </div>
  );
};
