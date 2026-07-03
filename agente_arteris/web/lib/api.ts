const API_BASE =
  typeof window !== "undefined"
    ? "" // usa proxy Next.js → backend :8001
    : process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8001";

async function fetchApi<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60000);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      signal: controller.signal,
      headers: { "Content-Type": "application/json", ...init?.headers },
      cache: "no-store",
    });
    if (!res.ok) {
      const body = await res.text().catch(() => "");
      throw new Error(`API ${path}: ${res.status} ${body.slice(0, 120)}`);
    }
    return res.json();
  } finally {
    clearTimeout(timeout);
  }
}

export const api = {
  dashboard: () => fetchApi<DashboardData>("/api/dashboard"),
  segments: (limit = 65) => fetchApi<SegmentDetail[]>(`/api/segments?limit=${limit}`),
  segment: (id: string) => fetchApi<SegmentDetail>(`/api/segments/${id}`),
  geo: () => fetchApi<GeoFeatureCollection>("/api/geo/segments"),
  simulate: (investimento_brl: number) =>
    fetchApi<SimulateResult>("/api/simulate", {
      method: "POST",
      body: JSON.stringify({ investimento_brl }),
    }),
  chat: (pergunta: string) =>
    fetchApi<ChatResult>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ pergunta }),
    }),
  esg: () => fetchApi<EsgData>("/api/esg"),
};

export interface DashboardData {
  ano_referencia: number;
  kpis: {
    acidentes_evitaveis_pct: number;
    reducao_co2_pct: number;
    economia_manutencao_milhoes: number;
    trechos_criticos: number;
    sensores_recomendados: number;
    indice_esg: number;
    total_acidentes_ano: number;
    total_mortos_ano: number;
  };
  historico_acidentes: { ano: number; acidentes: number; mortos: number }[];
  distribuicao_risco: Record<string, number>;
}

export interface SegmentDetail {
  trecho_id: string;
  km_inicio: number;
  km_fim: number;
  km_label: string;
  classe: string;
  classe_label: string;
  score: number;
  cor: string;
  acidentes_ano: number;
  mortos_ano: number;
  prob_acidente_grave_pct: number;
  motivos: string[];
  sensores: { tipo: string; label: string; custo_brl: number }[];
  investimento_brl: number;
  roi_meses: number;
  latitude: number;
  longitude: number;
  indice_degradacao: number;
  historico?: { acidentes_total: number; mortos_total: number; periodo: string };
}

export interface SimulateResult {
  investimento_brl: number;
  sensores_implantados: number;
  trechos_atendidos: number;
  impacto: {
    reducao_acidentes_graves_pct: number;
    reducao_co2_pct: number;
    vida_util_pavimento_pct: number;
  };
  mensagem_executiva: string;
  detalhe_trechos: { trecho_id: string; km: string; classe: string }[];
}

export interface ChatResult {
  resposta: string;
  provider: string;
}

export interface EsgData {
  indice_esg: number;
  ods: { id: number; nome: string; contribuicao: string }[];
  pilares: Record<string, number>;
  trechos_criticos: number;
}

export interface GeoFeature {
  type: "Feature";
  properties: SegmentDetail & { sensores_labels?: string[] };
  geometry: { type: string; coordinates: number[] | number[][] };
}

export interface GeoFeatureCollection {
  type: "FeatureCollection";
  features: GeoFeature[];
}
