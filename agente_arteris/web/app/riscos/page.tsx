"use client";

import { useEffect, useState } from "react";
import { api, SegmentDetail } from "@/lib/api";

const CLASSE_STYLE: Record<string, string> = {
  Muito_Alta: "bg-red-100 text-red-800 border-red-300",
  Alta: "bg-orange-100 text-orange-800 border-orange-300",
  Media: "bg-yellow-100 text-yellow-800 border-yellow-300",
  Baixa: "bg-green-100 text-green-800 border-green-300",
};

export default function RiscosPage() {
  const [segments, setSegments] = useState<SegmentDetail[]>([]);
  const [filter, setFilter] = useState<string>("all");

  useEffect(() => {
    api.segments(65).then(setSegments).catch((e) => console.error("Riscos:", e));
  }, []);

  const filtered =
    filter === "all" ? segments : segments.filter((s) => s.classe === filter);

  return (
    <div>
      <header className="mb-6">
        <h1 className="page-title">Predição de Riscos</h1>
        <p className="page-subtitle">
          Classificação CatBoost · Baixa · Média · Alta · Muito Alta · Explicável via SHAP
        </p>
      </header>

      <div className="mb-4 flex flex-wrap gap-2">
        {[
          ["all", "Todos"],
          ["Muito_Alta", "Crítico"],
          ["Alta", "Alto"],
          ["Media", "Médio"],
          ["Baixa", "Baixo"],
        ].map(([k, l]) => (
          <button
            key={k}
            onClick={() => setFilter(k)}
            className={`rounded-full px-3 py-1.5 text-sm ${
              filter === k
                ? "bg-arteris-green text-white"
                : "border border-[#d7d7d7] bg-white text-[#474f60] hover:border-arteris-green"
            }`}
          >
            {l}
          </button>
        ))}
      </div>

      <div className="overflow-hidden rounded-[5px] border border-[#d7d7d7] bg-white">
        <table className="w-full text-left text-sm">
          <thead className="bg-[#e7edf4] text-[#474f60]">
            <tr>
              <th className="p-3">Trecho</th>
              <th className="p-3">Classe</th>
              <th className="p-3">Score</th>
              <th className="p-3">Prob. grave</th>
              <th className="p-3">Acidentes</th>
              <th className="p-3">Mortos</th>
              <th className="p-3">Sensores</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((s) => (
              <tr key={s.trecho_id} className="border-t border-[#d7d7d7] hover:bg-[#e7edf4]/50">
                <td className="p-3 font-medium text-black">{s.km_label}</td>
                <td className="p-3">
                  <span
                    className={`rounded-full border px-2 py-0.5 text-xs ${CLASSE_STYLE[s.classe]}`}
                  >
                    {s.classe_label}
                  </span>
                </td>
                <td className="p-3">{s.score}</td>
                <td className="p-3 text-red-700">{s.prob_acidente_grave_pct}%</td>
                <td className="p-3">{s.acidentes_ano}</td>
                <td className="p-3">{s.mortos_ano}</td>
                <td className="p-3 text-[#474f60]">{s.sensores.length || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
