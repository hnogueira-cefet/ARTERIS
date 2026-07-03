"use client";

import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { Activity, Cpu, Leaf, Shield, TrendingDown, Wallet } from "lucide-react";
import KPICard from "@/components/KPICard";
import { api, DashboardData } from "@/lib/api";

const PIE_COLORS: Record<string, string> = {
  Baixa: "#009265",
  Media: "#f5a900",
  Alta: "#f97316",
  Muito_Alta: "#ef4444",
};

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => console.error("Dashboard:", e));
  }, []);

  if (!data) {
    return (
      <div className="flex flex-col items-center justify-center gap-3 py-20 text-[#474f60]">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-arteris-green border-t-transparent" />
        <p>Carregando indicadores ESG...</p>
        <p className="text-xs text-gray-500">Aguarde — processando dados da BR-101/RJ</p>
      </div>
    );
  }

  const { kpis } = data;
  const pieData = Object.entries(data.distribuicao_risco).map(([name, value]) => ({
    name: name.replace("_", " "),
    value,
    fill: PIE_COLORS[name] || "#64748b",
  }));

  return (
    <div>
      <header className="mb-8">
        <h1 className="page-title">Dashboard Executivo ESG</h1>
        <p className="page-subtitle">
          Indicadores estratégicos · BR-101/RJ · Referência {data.ano_referencia}
        </p>
      </header>

      <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <KPICard
          title="Acidentes evitáveis (estimativa)"
          value={`${kpis.acidentes_evitaveis_pct}%`}
          subtitle="Com implantação IoT prioritária"
          icon={TrendingDown}
          accent="emerald"
        />
        <KPICard
          title="Redução estimada CO₂"
          value={`${kpis.reducao_co2_pct}%`}
          subtitle="Otimização de tráfego e manutenção"
          icon={Leaf}
          accent="blue"
        />
        <KPICard
          title="Economia manutenção"
          value={`R$ ${kpis.economia_manutencao_milhoes}M`}
          subtitle="Preventiva vs. corretiva (5 anos)"
          icon={Wallet}
          accent="amber"
        />
        <KPICard
          title="Trechos críticos"
          value={String(kpis.trechos_criticos)}
          subtitle="Alta e muito alta criticidade"
          icon={Shield}
          accent="rose"
        />
        <KPICard
          title="Sensores recomendados"
          value={String(kpis.sensores_recomendados)}
          subtitle="IoT prioritário na malha"
          icon={Cpu}
          accent="blue"
        />
        <KPICard
          title="Índice ESG"
          value={String(kpis.indice_esg)}
          subtitle={`${kpis.total_acidentes_ano} acidentes · ${kpis.total_mortos_ano} mortos/ano`}
          icon={Activity}
          accent="emerald"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-4 font-semibold text-black">Histórico de acidentes</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={data.historico_acidentes}>
              <XAxis dataKey="ano" stroke="#474f60" fontSize={12} />
              <YAxis stroke="#474f60" fontSize={12} />
              <Tooltip contentStyle={{ background: "#fff", border: "1px solid #d7d7d7" }} />
              <Bar dataKey="acidentes" fill="#009265" name="Acidentes" radius={[4, 4, 0, 0]} />
              <Bar dataKey="mortos" fill="#f5a900" name="Mortos" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h2 className="mb-4 font-semibold text-black">Distribuição de risco</h2>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                {pieData.map((entry, i) => (
                  <Cell key={i} fill={entry.fill} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "#fff", border: "1px solid #d7d7d7" }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
