"""API REST FastAPI para inferência, explicações e agente conversacional."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from machine_learning.src.agent.orchestrator import AgenteSSH
from machine_learning.src.config import CUSTO_SENSOR_BRL, SENSORES_IOT
from machine_learning.src.features.engineering import (
    carregar_dataset,
    criar_features,
    criar_target_criticidade,
    criar_target_iot,
    criar_target_pavimento,
)
from machine_learning.src.xai.explainer import explicar_trecho

app = FastAPI(
    title="Smart Sustainable Highways API",
    description="API de ML, XAI e ESG para rodovias inteligentes — Arteris BR-101/RJ",
    version="1.0.0",
)

agente = AgenteSSH()


class ChatRequest(BaseModel):
    pergunta: str


class ChatResponse(BaseModel):
    resposta: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "ssh-api"}


@app.get("/api/v1/explain/{trecho_id}")
def explain_trecho(trecho_id: str, ano: int = 2025):
    try:
        return explicar_trecho(trecho_id, ano)
    except FileNotFoundError:
        raise HTTPException(503, "Modelos não treinados. Execute train_all primeiro.")
    except ValueError as e:
        raise HTTPException(404, str(e))


@app.get("/api/v1/recommend-iot/{trecho_id}")
def recommend_iot(trecho_id: str, ano: int = 2025):
    df = carregar_dataset()
    df = criar_features(df)
    df = criar_target_criticidade(df)
    df = criar_target_iot(df)

    row = df[(df["trecho_id"] == trecho_id) & (df["ano"] == ano)]
    if row.empty:
        row = df[df["trecho_id"] == trecho_id].sort_values("ano").tail(1)
    if row.empty:
        raise HTTPException(404, f"Trecho {trecho_id} não encontrado.")

    r = row.iloc[0]
    recomendacoes = {}
    custo_total = 0
    for sensor in SENSORES_IOT:
        necessario = bool(r.get(sensor, 0))
        custo = CUSTO_SENSOR_BRL[sensor] if necessario else 0
        custo_total += custo
        recomendacoes[sensor] = {"necessario": necessario, "custo_brl": custo}

    return {
        "trecho_id": trecho_id,
        "km_inicio": float(r["km_inicio"]),
        "km_fim": float(r["km_fim"]),
        "recomendacoes": recomendacoes,
        "investimento_estimado_brl": custo_total,
    }


@app.get("/api/v1/segments")
def list_segments(sort: str = "criticidade", limit: int = 20, ano: int = 2025):
    df = carregar_dataset()
    df = criar_features(df)
    df = criar_target_criticidade(df)

    subset = df[df["ano"] == ano] if ano in df["ano"].values else df
    if sort == "criticidade":
        subset = subset.nlargest(limit, "score_criticidade")

    cols = ["trecho_id", "km_inicio", "km_fim", "score_criticidade", "classe_criticidade", "acidentes", "mortos"]
    return subset[cols].to_dict(orient="records")


@app.get("/api/v1/esg/{trecho_id}")
def esg_indicators(trecho_id: str, ano: int = 2025):
    df = carregar_dataset()
    df = criar_features(df)
    df = criar_target_criticidade(df)
    df = criar_target_pavimento(df)

    row = df[(df["trecho_id"] == trecho_id) & (df["ano"] == ano)]
    if row.empty:
        row = df[df["trecho_id"] == trecho_id].sort_values("ano").tail(1)
    if row.empty:
        raise HTTPException(404, f"Trecho {trecho_id} não encontrado.")

    r = row.iloc[0]
    vdm = r["vdm"] if r["vdm"] > 0 else 5000
    isv = max(0, 100 - r["mortos"] * 10)

    return {
        "trecho_id": trecho_id,
        "reducao_co2_est_ton_ano": round(vdm * 5 * 365 * 0.12 * 0.08 / 1000, 1),
        "indice_seguranca_viaria": round(isv, 1),
        "indice_esg_rodoviario": round(isv * 0.65 + 25, 1),
        "economia_manutencao_5anos_brl": round(r["indice_degradacao"] * 5000, 0),
        "ods_alinhados": [3, 9, 11, 12, 13, 15, 17],
    }


@app.post("/api/v1/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    return ChatResponse(resposta=agente.responder(request.pergunta))
