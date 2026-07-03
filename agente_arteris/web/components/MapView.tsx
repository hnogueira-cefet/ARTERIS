"use client";

import { useEffect, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Popup, Polyline, useMap } from "react-leaflet";
import type { SegmentDetail } from "@/lib/api";
import { api } from "@/lib/api";

function FitSegments({ segments }: { segments: SegmentDetail[] }) {
  const map = useMap();
  useEffect(() => {
    if (!segments.length) return;
    const coords: [number, number][] = segments.map((s) => [s.latitude, s.longitude]);
    map.fitBounds(coords, { padding: [50, 50] });
  }, [segments, map]);
  return null;
}

export default function MapView({
  onSelect,
  selectedId,
}: {
  onSelect?: (s: SegmentDetail) => void;
  selectedId?: string;
}) {
  const [segments, setSegments] = useState<SegmentDetail[]>([]);
  const [corredor, setCorredor] = useState<[number, number][]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api.segments(65),
      fetch("/api/geo/corredor")
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null),
    ])
      .then(([segs, geo]) => {
        setSegments(segs);
        if (geo?.features?.[0]?.geometry?.coordinates) {
          const coords = geo.features[0].geometry.coordinates as number[][];
          setCorredor(coords.map((c) => [c[1], c[0]] as [number, number]));
        }
      })
      .catch(() => setError("Erro ao carregar mapa. Execute o backend na porta 8001."));
  }, []);

  if (error) return <div className="card text-red-700">{error}</div>;

  return (
    <div className="relative h-[calc(100vh-8rem)] min-h-[480px]">
      <MapContainer center={[-22.5, -42.5]} zoom={8} className="h-full w-full rounded-[5px]" scrollWheelZoom>
        <TileLayer
          attribution='&copy; OpenStreetMap'
          url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
        />
        {segments.length > 0 && <FitSegments segments={segments} />}
        {corredor.length > 0 && (
          <Polyline positions={corredor} pathOptions={{ color: "#64748b", weight: 3, opacity: 0.6 }} />
        )}
        {segments.map((s) => (
          <CircleMarker
            key={s.trecho_id}
            center={[s.latitude, s.longitude]}
            radius={selectedId === s.trecho_id ? 12 : 8}
            pathOptions={{
              color: s.cor,
              fillColor: s.cor,
              fillOpacity: 0.9,
              weight: 2,
            }}
            eventHandlers={{ click: () => onSelect?.(s) }}
          >
            <Popup>
              <strong>{s.km_label}</strong>
              <br />
              {s.classe_label} — score {s.score}
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
      <div className="absolute bottom-4 left-4 z-[1000] rounded-[5px] border border-[#d7d7d7] bg-white/95 p-3 text-xs shadow-md">
        <p className="mb-2 font-semibold text-black">Legenda de risco · {segments.length} trechos</p>
        {[
          ["#22c55e", "Baixo"],
          ["#eab308", "Médio"],
          ["#f97316", "Alto"],
          ["#ef4444", "Crítico"],
        ].map(([c, l]) => (
          <div key={l} className="flex items-center gap-2 py-0.5">
            <span className="h-3 w-3 rounded-full" style={{ background: c }} />
            {l}
          </div>
        ))}
      </div>
    </div>
  );
}
