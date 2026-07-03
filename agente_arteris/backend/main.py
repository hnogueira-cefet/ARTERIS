"""API Gateway — Arteris Smart Sustainable Highways Platform."""

import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent.parent
AGENTE_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
load_dotenv(AGENTE_ROOT / ".env")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agente_arteris.backend.services.agent_llm import chat as agent_chat
from agente_arteris.backend.services.dashboard import compute_dashboard_kpis
from agente_arteris.backend.services.data_loader import (
    get_prepared_df,
    get_segments_year,
    segment_detail,
)
from agente_arteris.backend.services.geo import build_geojson, get_corredor_outline
from agente_arteris.backend.services.simulator import simulate_investment

app = FastAPI(
    title="Arteris Smart Sustainable Highways Platform",
    description="API Gateway — Dashboard, Mapa, ML, Simulador e Agente IA",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://arteris-web:3000",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def warmup_cache():
    """Pré-carrega dataset na memória para evitar timeout na 1ª requisição."""
    get_prepared_df()


class ChatRequest(BaseModel):
    pergunta: str = Field(..., min_length=2)


class SimulateRequest(BaseModel):
    investimento_brl: float = Field(5_000_000, ge=100_000, le=500_000_000)
    ano: int | None = None


@app.get("/health")
def health():
    return {"status": "ok", "platform": "arteris-ssh"}


@app.get("/api/dashboard")
def dashboard(ano: int | None = None):
    return compute_dashboard_kpis(ano)


@app.get("/api/segments")
def list_segments(limit: int = 65, ano: int | None = None):
    df = get_segments_year(ano).nlargest(limit, "score_criticidade")
    return [segment_detail(row) for _, row in df.iterrows()]


@app.get("/api/segments/{trecho_id}")
def get_segment(trecho_id: str, ano: int | None = None):
    df = get_segments_year(ano)
    row = df[df["trecho_id"] == trecho_id]
    if row.empty:
        hist = get_prepared_df()
        h = hist[hist["trecho_id"] == trecho_id]
        if h.empty:
            raise HTTPException(404, "Trecho não encontrado")
        acc = int(h["acidentes"].sum())
        mort = int(h["mortos"].sum())
        latest = h.sort_values("ano").tail(1).iloc[0]
        detail = segment_detail(latest)
        detail["historico"] = {"acidentes_total": acc, "mortos_total": mort, "periodo": "2010-2025"}
        return detail
    detail = segment_detail(row.iloc[0])
    hist = get_prepared_df()
    h = hist[hist["trecho_id"] == trecho_id]
    detail["historico"] = {
        "acidentes_total": int(h["acidentes"].sum()),
        "mortos_total": int(h["mortos"].sum()),
        "periodo": "2010-2025",
    }
    return detail


@app.get("/api/geo/segments")
def geo_segments(ano: int | None = None):
    return build_geojson(ano)


@app.get("/api/geo/corredor")
def geo_corredor():
    data = get_corredor_outline()
    if not data:
        raise HTTPException(404, "GeoJSON do corredor não encontrado")
    return data


@app.post("/api/simulate")
def simulate(body: SimulateRequest):
    return simulate_investment(body.investimento_brl, body.ano)


@app.post("/api/chat")
async def chat_endpoint(body: ChatRequest):
    return await agent_chat(body.pergunta)


@app.get("/api/esg")
def esg_summary(ano: int | None = None):
    kpis = compute_dashboard_kpis(ano)
    return {
        "indice_esg": kpis["kpis"]["indice_esg"],
        "ods": [
            {"id": 3, "nome": "Saúde e bem-estar", "contribuicao": "Redução de mortes no trânsito"},
            {"id": 9, "nome": "Indústria e inovação", "contribuicao": "Infraestrutura IoT inteligente"},
            {"id": 11, "nome": "Cidades sustentáveis", "contribuicao": "Mobilidade segura"},
            {"id": 12, "nome": "Consumo responsável", "contribuicao": "Manutenção preditiva"},
            {"id": 13, "nome": "Ação climática", "contribuicao": "Redução de emissões CO₂"},
            {"id": 15, "nome": "Vida terrestre", "contribuicao": "Gestão ambiental e redução de impactos na fauna e flora ao longo do corredor"},
            {"id": 17, "nome": "Parcerias e meios de implementação", "contribuicao": "Integração de dados públicos e parcerias entre concessionária, órgãos e tecnologia"},
        ],
        "pilares": {
            "seguranca_viaria": kpis["kpis"]["acidentes_evitaveis_pct"],
            "sustentabilidade": kpis["kpis"]["reducao_co2_pct"],
            "economia": kpis["kpis"]["economia_manutencao_milhoes"],
            "inovacao": kpis["kpis"]["sensores_recomendados"],
        },
        "trechos_criticos": kpis["kpis"]["trechos_criticos"],
    }
