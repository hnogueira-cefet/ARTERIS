"""Engenharia de features para modelos SSH."""

import logging

import numpy as np
import pandas as pd

from machine_learning.src.config import (
    ANO_FIM,
    ANO_INICIO,
    CLASSES_CRITICIDADE,
    DATASET_PARQUET,
    SENSORES_IOT,
)

logger = logging.getLogger(__name__)


def carregar_dataset(path=None) -> pd.DataFrame:
    path = path or DATASET_PARQUET
    df = pd.read_parquet(path)
    logger.info("Dataset carregado: %d linhas, %d colunas", len(df), len(df.columns))
    return df


def criar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Cria features derivadas para modelagem."""
    out = df.sort_values(["trecho_id", "ano"]).copy()

    out["taxa_mortalidade"] = out["mortos"] / (out["acidentes"] + 1)
    out["taxa_gravidade"] = (out["mortos"] + out["feridos_graves"]) / (out["acidentes"] + 1)
    out["acidentes_por_vdm"] = out["acidentes"] / (out["vdm"] / 1000 + 1)
    out["densidade_estrutural"] = (out["pontes"] + out["tuneis"]) / 5.0

    out["acidentes_lag1"] = out.groupby("trecho_id")["acidentes"].shift(1).fillna(0)
    out["mortos_lag1"] = out.groupby("trecho_id")["mortos"].shift(1).fillna(0)
    out["acidentes_media_3a"] = (
        out.groupby("trecho_id")["acidentes"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
    )

    out["qtd_pontes"] = out["pontes"]
    out["qtd_tuneis"] = out["tuneis"]

    return out


def calcular_score_criticidade(row: pd.Series) -> float:
    score = 0.0
    score += min(row.get("acidentes", 0) * 2, 30)
    score += min(row.get("mortos", 0) * 10, 30)
    score += min(row.get("vdm", 0) / 1000 * 10, 15)
    score += min(row.get("pontes", 0) * 3, 15)
    score += min(row.get("chuva_media", 0) * 20, 10)
    return min(score, 100)


def classificar_criticidade(score: float) -> str:
    if score <= 25:
        return "Baixa"
    if score <= 50:
        return "Media"
    if score <= 75:
        return "Alta"
    return "Muito_Alta"


def criar_target_criticidade(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["score_criticidade"] = out.apply(calcular_score_criticidade, axis=1)
    out["classe_criticidade"] = out["score_criticidade"].apply(classificar_criticidade)
    return out


def indice_degradacao_proxy(row: pd.Series) -> float:
    idx = 0.0
    idx += min((ANO_FIM - ANO_INICIO) * 0.5, 30)
    vdm = row.get("vdm", 0)
    idx += min(vdm / 500 * 15, 25) if vdm > 0 else 10
    idx += min(row.get("acidentes", 0) * 1.5, 20)
    idx += 15 if row.get("pontes", 0) > 0 else 0
    idx += 10 if row.get("chuva_media", 0) > 0.2 else 0
    return min(idx, 100)


def criar_target_pavimento(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["indice_degradacao"] = out.apply(indice_degradacao_proxy, axis=1)
    return out


def criar_target_iot(df: pd.DataFrame) -> pd.DataFrame:
    """Cria labels binários para recomendação IoT."""
    out = df.copy()

    regras = {
        "radar_inteligente": lambda r: r["vdm"] > 5000 or r["acidentes"] > 8,
        "sensor_meteorologico": lambda r: r["chuva_media"] > 0.15,
        "sensor_estrutural": lambda r: r["pontes"] > 0 and r.get("score_criticidade", 0) > 50,
        "camera_ia": lambda r: r["acidentes"] > 10,
        "sensor_vibracao": lambda r: r.get("indice_degradacao", 0) > 60,
        "monitor_ponte": lambda r: r["pontes"] > 2,
    }

    for sensor in SENSORES_IOT:
        out[sensor] = out.apply(regras[sensor], axis=1).astype(int)

    return out


def split_temporal(
    df: pd.DataFrame,
    ano_train_fim: int = 2020,
    ano_val_fim: int = 2022,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    train = df[df["ano"] <= ano_train_fim]
    val = df[(df["ano"] > ano_train_fim) & (df["ano"] <= ano_val_fim)]
    test = df[df["ano"] > ano_val_fim]
    return train, val, test
