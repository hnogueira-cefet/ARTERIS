"""Modelo de predição de acidentes — XGBoost."""

import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score

from machine_learning.src.config import MODELS_DIR

logger = logging.getLogger(__name__)

try:
    from xgboost import XGBRegressor

    _HAS_XGB = True
except Exception:
    _HAS_XGB = False
    logger.warning("XGBoost indisponível — usando GradientBoostingRegressor como fallback")


def _preparar_X(df: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    X = df[feature_cols].copy()
    for col in X.select_dtypes(include=["object", "category"]).columns:
        X[col] = X[col].astype("category").cat.codes
    return X.fillna(0)


def treinar_modelo_acidentes(
    train: pd.DataFrame,
    val: pd.DataFrame,
    test: pd.DataFrame,
    feature_cols: list[str],
) -> dict:
    X_train = _preparar_X(train, feature_cols)
    X_val = _preparar_X(val, feature_cols)
    X_test = _preparar_X(test, feature_cols)

    if _HAS_XGB:
        model_count = XGBRegressor(
            objective="count:poisson",
            max_depth=6,
            n_estimators=200,
            learning_rate=0.05,
            random_state=42,
        )
        model_count.fit(X_train, train["acidentes"], eval_set=[(X_val, val["acidentes"])], verbose=False)
        model_sev = XGBRegressor(
            objective="reg:squarederror",
            max_depth=5,
            n_estimators=150,
            learning_rate=0.08,
            random_state=42,
        )
    else:
        model_count = GradientBoostingRegressor(
            max_depth=6, n_estimators=200, learning_rate=0.05, random_state=42,
        )
        model_count.fit(X_train, train["acidentes"])
        model_sev = GradientBoostingRegressor(
            max_depth=5, n_estimators=150, learning_rate=0.08, random_state=42,
        )

    severidade = train["mortos"] + train["feridos_graves"]
    if _HAS_XGB:
        model_sev.fit(X_train, severidade, eval_set=[(X_val, val["mortos"] + val["feridos_graves"])], verbose=False)
    else:
        model_sev.fit(X_train, severidade)

    pred_count = model_count.predict(X_test)
    pred_sev = model_sev.predict(X_test)
    actual_sev = test["mortos"] + test["feridos_graves"]

    metrics = {
        "mae_acidentes": float(mean_absolute_error(test["acidentes"], pred_count)),
        "r2_severidade": float(r2_score(actual_sev, pred_sev)) if len(actual_sev) > 1 else 0.0,
    }

    out_dir = MODELS_DIR / "acidentes"
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model_count, out_dir / "model_count.joblib")
    joblib.dump(model_sev, out_dir / "model_severidade.joblib")
    joblib.dump(feature_cols, out_dir / "feature_cols.joblib")

    logger.info("Modelo acidentes — MAE: %.2f, R² severidade: %.3f", metrics["mae_acidentes"], metrics["r2_severidade"])
    return metrics
