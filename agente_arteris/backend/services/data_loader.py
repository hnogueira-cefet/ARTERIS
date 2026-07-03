"""Carrega e prepara dados ML para a plataforma."""

import json
import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from machine_learning.src.config import CUSTO_SENSOR_BRL, SENSORES_IOT
from machine_learning.src.features.engineering import (
    carregar_dataset,
    criar_features,
    criar_target_criticidade,
    criar_target_iot,
    criar_target_pavimento,
)

RISK_COLORS = {
    "Baixa": "#22c55e",
    "Media": "#eab308",
    "Alta": "#f97316",
    "Muito_Alta": "#ef4444",
}

RISK_LABELS = {
    "Baixa": "Baixo risco",
    "Media": "Médio risco",
    "Alta": "Alto risco",
    "Muito_Alta": "Crítico",
}


@lru_cache(maxsize=1)
def get_prepared_df() -> pd.DataFrame:
    df = carregar_dataset()
    df = criar_features(df)
    df = criar_target_criticidade(df)
    df = criar_target_pavimento(df)
    df = criar_target_iot(df)
    return df


def get_latest_year(df: pd.DataFrame | None = None) -> int:
    df = df if df is not None else get_prepared_df()
    return int(df["ano"].max())


def get_segments_year(ano: int | None = None) -> pd.DataFrame:
    df = get_prepared_df()
    ano = ano or get_latest_year(df)
    return df[df["ano"] == ano].copy()


def parse_geometry(geom_raw) -> dict | None:
    if geom_raw is None or (isinstance(geom_raw, float) and pd.isna(geom_raw)):
        return None
    if isinstance(geom_raw, dict):
        return geom_raw
    try:
        return json.loads(geom_raw)
    except (json.JSONDecodeError, TypeError):
        return None


def segment_detail(row: pd.Series) -> dict:
    iot_cols = SENSORES_IOT
    sensores = []
    custo = 0
    for s in iot_cols:
        if int(row.get(s, 0)) == 1:
            label = s.replace("_", " ").title()
            sensores.append({"tipo": s, "label": label, "custo_brl": CUSTO_SENSOR_BRL[s]})
            custo += CUSTO_SENSOR_BRL[s]

    prob_grave = min(95, max(15, row["score_criticidade"] * 0.9 + row["taxa_gravidade"] * 10))

    motivos = []
    if row.get("tipo_pista") and str(row["tipo_pista"]) != "Eixo Principal":
        motivos.append("pista simples ou de acesso")
    if row.get("vdm", 0) > 5000 or row.get("vdm", 0) == 0:
        motivos.append("elevado VDM estimado no corredor")
    if row.get("chuva_media", 0) > 0.12:
        motivos.append("chuva recorrente")
    if row.get("mortos", 0) > 0:
        motivos.append("alta mortalidade histórica")
    if row.get("pontes", 0) > 0:
        motivos.append(f"presença de {int(row['pontes'])} ponte(s)")
    if not motivos:
        motivos.append("histórico de acidentes acima da média do corredor")

    roi_meses = 36
    if custo > 0:
        beneficio_anual = row["acidentes"] * 45000 + row.get("indice_degradacao", 40) * 800
        roi_meses = max(12, min(48, int(custo / max(beneficio_anual / 12, 1))))

    return {
        "trecho_id": row["trecho_id"],
        "km_inicio": float(row["km_inicio"]),
        "km_fim": float(row["km_fim"]),
        "km_label": f"KM {int(row['km_inicio'])}-{int(row['km_fim']) if row['km_fim'] > row['km_inicio'] else int(row['km_inicio']) + 5}",
        "classe": row["classe_criticidade"],
        "classe_label": RISK_LABELS.get(row["classe_criticidade"], row["classe_criticidade"]),
        "score": round(float(row["score_criticidade"]), 1),
        "cor": RISK_COLORS.get(row["classe_criticidade"], "#94a3b8"),
        "acidentes_ano": int(row["acidentes"]),
        "mortos_ano": int(row["mortos"]),
        "prob_acidente_grave_pct": round(prob_grave, 0),
        "motivos": motivos,
        "sensores": sensores,
        "investimento_brl": custo,
        "roi_meses": roi_meses,
        "latitude": float(row["latitude"]),
        "longitude": float(row["longitude"]),
        "indice_degradacao": round(float(row.get("indice_degradacao", 0)), 1),
    }
