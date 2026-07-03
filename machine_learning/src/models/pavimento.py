"""Modelo de manutenção preditiva de pavimento — XGBoost."""

import logging

import logging

import joblib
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


def treinar_modelo_pavimento(
    train: pd.DataFrame,
    val: pd.DataFrame,
    test: pd.DataFrame,
    feature_cols: list[str],
) -> dict:
    if _HAS_XGB:
        model = XGBRegressor(
            objective="reg:squarederror",
            max_depth=5,
            n_estimators=150,
            learning_rate=0.08,
            random_state=42,
        )
    else:
        model = GradientBoostingRegressor(
            max_depth=5, n_estimators=150, learning_rate=0.08, random_state=42,
        )

    X_train = _preparar_X(train, feature_cols)
    X_test = _preparar_X(test, feature_cols)

    if _HAS_XGB:
        model.fit(
            X_train,
            train["indice_degradacao"],
            eval_set=[(_preparar_X(val, feature_cols), val["indice_degradacao"])],
            verbose=False,
        )
    else:
        model.fit(X_train, train["indice_degradacao"])

    pred = model.predict(X_test)
    metrics = {
        "mae": float(mean_absolute_error(test["indice_degradacao"], pred)),
        "r2": float(r2_score(test["indice_degradacao"], pred)) if len(test) > 1 else 0.0,
    }

    out_dir = MODELS_DIR / "pavimento"
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out_dir / "model.joblib")
    joblib.dump(feature_cols, out_dir / "feature_cols.joblib")

    logger.info("Modelo pavimento — MAE: %.2f, R²: %.3f", metrics["mae"], metrics["r2"])
    return metrics
