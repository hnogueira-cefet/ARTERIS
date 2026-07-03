"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import type { SegmentDetail } from "@/lib/api";
import SegmentPanel from "@/components/SegmentPanel";

const MapView = dynamic(() => import("@/components/MapView"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[480px] items-center justify-center rounded-[5px] bg-[#e7edf4] text-[#474f60]">
      Carregando mapa...
    </div>
  ),
});

export default function MapaPage() {
  const [selected, setSelected] = useState<SegmentDetail | null>(null);

  return (
    <div>
      <header className="mb-6">
        <h1 className="page-title">Mapa Inteligente da BR-101</h1>
        <p className="page-subtitle">
          65 segmentos de 5 km · OpenStreetMap · Coloração por modelo de criticidade
        </p>
      </header>
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <MapView selectedId={selected?.trecho_id} onSelect={(s) => setSelected(s)} />
        </div>
        <div className="min-h-[480px]">
          <SegmentPanel segment={selected} />
        </div>
      </div>
    </div>
  );
}
