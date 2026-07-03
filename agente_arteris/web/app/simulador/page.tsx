"use client";

import { useState } from "react";
import { api, SimulateResult } from "@/lib/api";

const PRESETS = [1_000_000, 2_500_000, 5_000_000, 10_000_000, 25_000_000];

export default function SimuladorPage() {
  const [valor, setValor] = useState(5_000_000);
  const [result, setResult] = useState<SimulateResult | null>(null);
  const [loading, setLoading] = useState(false);

  async function simular(v?: number) {
    const inv = v ?? valor;
    setLoading(true);
    try {
      const r = await api.simulate(inv);
      setResult(r);
      if (v) setValor(v);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl">
      <header className="mb-8">
        <h1 className="page-title">Simulador de Investimentos</h1>
        <p className="page-subtitle">
          O que acontece se investirmos na BR-101/RJ em sensores IoT prioritários?
        </p>
      </header>

      <div className="card mb-6">
        <label className="text-sm text-[#474f60]">Valor do investimento (R$)</label>
        <input
          type="range"
          min={500000}
          max={30000000}
          step={500000}
          value={valor}
          onChange={(e) => setValor(Number(e.target.value))}
          className="mt-2 w-full accent-arteris-green"
        />
        <p className="mt-2 text-2xl font-bold text-arteris-green">
          R$ {(valor / 1_000_000).toFixed(1)} milhões
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          {PRESETS.map((p) => (
            <button
              key={p}
              onClick={() => simular(p)}
              className="rounded-full border border-[#d7d7d7] bg-white px-3 py-1 text-sm text-black hover:border-arteris-green"
            >
              R$ {p / 1_000_000}M
            </button>
          ))}
        </div>
        <button
          onClick={() => simular()}
          disabled={loading}
          className="mt-4 w-full rounded-full bg-arteris-green py-3 font-semibold text-white hover:bg-[#007a54] disabled:opacity-50"
        >
          {loading ? "Simulando..." : "Simular impacto"}
        </button>
      </div>

      {result && (
        <div className="space-y-4">
          <div className="card border-arteris-green/30 bg-white">
            <p className="text-lg leading-relaxed text-black">{result.mensagem_executiva}</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="card text-center">
              <p className="text-3xl font-bold text-black">{result.sensores_implantados}</p>
              <p className="text-sm text-[#474f60]">sensores implantados</p>
            </div>
            <div className="card text-center">
              <p className="text-3xl font-bold text-arteris-green">
                {result.impacto.reducao_acidentes_graves_pct}%
              </p>
              <p className="text-sm text-[#474f60]">acidentes graves</p>
            </div>
            <div className="card text-center">
              <p className="text-3xl font-bold text-blue-700">
                {result.impacto.reducao_co2_pct}%
              </p>
              <p className="text-sm text-[#474f60]">emissão CO₂</p>
            </div>
          </div>
          <div className="card">
            <p className="mb-2 font-medium text-black">
              +{result.impacto.vida_util_pavimento_pct}% vida útil do pavimento ·{" "}
              {result.trechos_atendidos} trechos atendidos
            </p>
            {result.detalhe_trechos?.length > 0 && (
              <ul className="text-sm text-[#474f60]">
                {result.detalhe_trechos.map((t) => (
                  <li key={t.trecho_id}>
                    km {t.km} — {t.classe.replace("_", " ")}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
