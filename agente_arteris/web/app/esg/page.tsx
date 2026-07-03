"use client";

import { useEffect, useState } from "react";
import { api, EsgData } from "@/lib/api";

export default function EsgPage() {
  const [data, setData] = useState<EsgData | null>(null);

  useEffect(() => {
    api.esg().then(setData).catch(console.error);
  }, []);

  if (!data)
    return (
      <div className="flex flex-col items-center gap-3 py-20 text-[#474f60]">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-arteris-green border-t-transparent" />
        <p>Carregando indicadores ESG...</p>
      </div>
    );

  return (
    <div>
      <header className="mb-8">
        <h1 className="page-title">ESG & Objetivos de Desenvolvimento Sustentável</h1>
        <p className="page-subtitle">Conexão da solução com metas Arteris e ONU</p>
      </header>

      <div className="card mb-8 text-center">
        <p className="text-sm text-[#474f60]">Índice ESG Rodoviário</p>
        <p className="text-6xl font-black gradient-text">{data.indice_esg}</p>
        <p className="text-gray-500">de 100 · {data.trechos_criticos} trechos críticos mapeados</p>
      </div>

      <h2 className="mb-4 text-xl font-semibold text-black">ODS impactados</h2>
      <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data.ods.map((o) => (
          <div key={o.id} className="card">
            <span className="text-2xl font-bold text-arteris-green">ODS {o.id}</span>
            <h3 className="mt-1 font-semibold text-black">{o.nome}</h3>
            <p className="mt-2 text-sm text-[#474f60]">{o.contribuicao}</p>
          </div>
        ))}
      </div>

      <h2 className="mb-4 text-xl font-semibold text-black">Pilares ESG</h2>
      <div className="grid gap-4 sm:grid-cols-2">
        {[
          ["Segurança viária", data.pilares.seguranca_viaria, "% acidentes evitáveis"],
          ["Sustentabilidade", data.pilares.sustentabilidade, "% CO₂"],
          ["Economia", data.pilares.economia, "M R$ manutenção"],
          ["Inovação IoT", data.pilares.inovacao, "sensores recomendados"],
        ].map(([t, v, u]) => (
          <div key={t as string} className="card flex justify-between">
            <span className="text-[#474f60]">{t}</span>
            <span className="font-bold text-black">
              {v} {u}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
