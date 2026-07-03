"""Modelo de recomendação IoT — CatBoost multi-label."""

import logging

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.metrics import f1_score

from machine_learning.src.config import MODELS_DIR, SENSORES_IOT
from machine_learning.src.models.criticidade import _colunas_categoricas

logger = logging.getLogger(__name__)


def treinar_modelo_iot(
    train: pd.DataFrame,
    val: pd.DataFrame,
    test: pd.DataFrame,
    feature_cols: list[str],
) -> dict:
    train = train.copy()
    test = test.copy()
    cat_features_names = _colunas_categoricas(train, feature_cols)
    for col in cat_features_names:
        combined = pd.concat([train[col], test[col]]).astype(str)
        categories = combined.unique()
        train[col] = pd.Categorical(train[col].astype(str), categories=categories)
        test[col] = pd.Categorical(test[col].astype(str), categories=categories)

    models = {}
    f1_scores = {}

    for sensor in SENSORES_IOT:
        model = CatBoostClassifier(
            iterations=250,
            depth=5,
            learning_rate=0.05,
            loss_function="Logloss",
            random_seed=42,
            verbose=0,
            cat_features=cat_features_names if cat_features_names else None,
        )
        X_train = train[feature_cols]
        X_test = test[feature_cols]

        y_train = train[sensor]
        y_test = test[sensor]
        if y_train.nunique() < 2:
            logger.warning("IoT %s — classe única no treino, pulando", sensor)
            f1_scores[sensor] = 0.0
            continue

        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        f1 = float(f1_score(y_test, pred, zero_division=0))
        f1_scores[sensor] = f1
        models[sensor] = model
        logger.info("IoT %s — F1: %.3f", sensor, f1)

    metrics = {"f1_por_sensor": f1_scores, "f1_macro": float(np.mean(list(f1_scores.values())))}

    out_dir = MODELS_DIR / "iot"
    out_dir.mkdir(parents=True, exist_ok=True)
    for sensor, model in models.items():
        model.save_model(str(out_dir / f"{sensor}.cbm"))
    joblib.dump(feature_cols, out_dir / "feature_cols.joblib")

    return metrics
