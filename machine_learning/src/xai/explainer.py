"""Motor de explicabilidade SHAP para modelos SSH."""

import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
from catboost import CatBoostClassifier

from machine_learning.src.config import MODELS_DIR, TRADUCAO_FEATURES
from machine_learning.src.features.engineering import (
    carregar_dataset,
    criar_features,
    criar_target_criticidade,
    criar_target_iot,
    criar_target_pavimento,
)
from machine_learning.src.xai.narrator import gerar_narrativa

logger = logging.getLogger(__name__)


def _carregar_modelo_criticidade():
    model_path = MODELS_DIR / "criticidade" / "model.cbm"
    features_path = MODELS_DIR / "criticidade" / "feature_cols.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Modelo não encontrado: {model_path}. Execute train_all primeiro.")
    model = CatBoostClassifier()
    model.load_model(str(model_path))
    feature_cols = joblib.load(features_path)
    return model, feature_cols


def _preparar_linha(trecho_id: str, ano: int = 2025) -> pd.DataFrame:
    df = carregar_dataset()
    df = criar_features(df)
    df = criar_target_criticidade(df)
    df = criar_target_pavimento(df)
    df = criar_target_iot(df)

    row = df[(df["trecho_id"] == trecho_id) & (df["ano"] == ano)]
    if row.empty:
        row = df[df["trecho_id"] == trecho_id].sort_values("ano").tail(1)
    if row.empty:
        raise ValueError(f"Trecho {trecho_id} não encontrado no dataset.")
    return row


def explicar_trecho(trecho_id: str, ano: int = 2025) -> dict:
    """Gera explicação SHAP completa para um trecho."""
    model, feature_cols = _carregar_modelo_criticidade()
    row = _preparar_linha(trecho_id, ano)

    X = row[feature_cols].copy()
    for col in X.columns:
        if str(X[col].dtype).startswith("str") or X[col].dtype == "object":
            X[col] = X[col].astype(str)
    pred = model.predict(X)[0]
    if isinstance(pred, (list, np.ndarray)):
        pred = pred[0]
    pred = str(pred)
    proba = model.predict_proba(X)[0]
    classes = model.classes_

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X)

    pred_idx = list(classes).index(pred) if pred in classes else 0

    if isinstance(shap_values, list):
        sv = np.array(shap_values[pred_idx][0])
    elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
        sv = shap_values[0, :, pred_idx]
    else:
        sv = np.array(shap_values[0])

    contribuicoes = {feature_cols[i]: float(sv[i]) for i in range(len(feature_cols))}
    contribuicoes_ordenadas = dict(sorted(contribuicoes.items(), key=lambda x: -abs(x[1])))

    resultado = {
        "trecho_id": trecho_id,
        "km_inicio": float(row["km_inicio"].iloc[0]),
        "km_fim": float(row["km_fim"].iloc[0]),
        "ano": int(row["ano"].iloc[0]),
        "predicao": {
            "classe_criticidade": str(pred),
            "score": float(row["score_criticidade"].iloc[0]),
            "probabilidades": {str(c): float(p) for c, p in zip(classes, proba)},
            "acidentes": int(row["acidentes"].iloc[0]),
            "mortos": int(row["mortos"].iloc[0]),
            "indice_degradacao": float(row["indice_degradacao"].iloc[0]),
        },
        "shap": contribuicoes_ordenadas,
        "narrativa": gerar_narrativa(trecho_id, contribuicoes_ordenadas, {
            "classe": str(pred),
            "km_inicio": float(row["km_inicio"].iloc[0]),
            "score": float(row["score_criticidade"].iloc[0]),
        }),
    }
    return resultado


if __name__ == "__main__":
    import sys
    import json

    tid = sys.argv[1] if len(sys.argv) > 1 else "BR101_RJ_120_125"
    result = explicar_trecho(tid)
    print(json.dumps(result, indent=2, ensure_ascii=False))
