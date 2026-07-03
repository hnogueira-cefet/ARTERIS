"""Testes do projeto Smart Sustainable Highways."""

import pandas as pd
import pytest

from machine_learning.src.features.engineering import (
    calcular_score_criticidade,
    classificar_criticidade,
    criar_features,
    criar_target_criticidade,
)


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "trecho_id": ["BR101_RJ_000_005"] * 3 + ["BR101_RJ_005_010"] * 3,
        "ano": [2023, 2024, 2025] * 2,
        "acidentes": [5, 8, 12, 2, 3, 4],
        "mortos": [1, 2, 3, 0, 0, 1],
        "feridos_graves": [2, 3, 5, 1, 1, 2],
        "chuva_media": [0.1, 0.15, 0.2, 0.08, 0.1, 0.12],
        "temperatura_media": [24, 25, 26, 23, 24, 25],
        "vdm": [3000, 3500, 4000, 1000, 1200, 1500],
        "velocidade_media": [80, 82, 85, 70, 72, 75],
        "pontes": [1, 1, 2, 0, 0, 0],
        "tuneis": [0, 0, 0, 0, 1, 1],
        "tipo_pista": ["Eixo Principal"] * 6,
    })


def test_criar_features(sample_df):
    result = criar_features(sample_df)
    assert "taxa_mortalidade" in result.columns
    assert "acidentes_lag1" in result.columns
    assert result.loc[result["ano"] == 2024, "acidentes_lag1"].iloc[0] == 5


def test_score_criticidade():
    row = pd.Series({"acidentes": 15, "mortos": 3, "vdm": 10000, "pontes": 4, "chuva_media": 0.2})
    score = calcular_score_criticidade(row)
    assert 50 < score <= 100
    assert classificar_criticidade(score) in ["Alta", "Muito_Alta"]


def test_target_criticidade(sample_df):
    result = criar_target_criticidade(sample_df)
    assert "classe_criticidade" in result.columns
    assert set(result["classe_criticidade"].unique()).issubset({"Baixa", "Media", "Alta", "Muito_Alta"})
