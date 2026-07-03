"""Modelo de classificação de criticidade — CatBoost."""

import logging

import joblib
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.metrics import classification_report, f1_score

from machine_learning.src.config import CLASSES_CRITICIDADE, MODELS_DIR

logger = logging.getLogger(__name__)


def _colunas_categoricas(df: pd.DataFrame, feature_cols: list[str]) -> list[str]:
    cats = []
    for col in feature_cols:
        if col not in df.columns:
            continue
        if df[col].dtype == "object" or str(df[col].dtype).startswith("str"):
            cats.append(col)
    return cats


def treinar_modelo_criticidade(
    train: pd.DataFrame,
    val: pd.DataFrame,
    test: pd.DataFrame,
    feature_cols: list[str],
) -> dict:
    train = train.copy()
    val = val.copy()
    test = test.copy()

    cat_features_names = _colunas_categoricas(train, feature_cols)
    for col in cat_features_names:
        combined = pd.concat([train[col], val[col], test[col]]).astype(str)
        categories = combined.unique()
        train[col] = pd.Categorical(train[col].astype(str), categories=categories)
        val[col] = pd.Categorical(val[col].astype(str), categories=categories)
        test[col] = pd.Categorical(test[col].astype(str), categories=categories)

    model = CatBoostClassifier(
        iterations=300,
        depth=6,
        learning_rate=0.05,
        loss_function="MultiClass",
        random_seed=42,
        verbose=0,
        cat_features=cat_features_names if cat_features_names else None,
    )

    X_train = train[feature_cols]
    X_val = val[feature_cols]
    X_test = test[feature_cols]

    model.fit(X_train, train["classe_criticidade"], eval_set=(X_val, val["classe_criticidade"]))

    pred = model.predict(X_test)
    f1_macro = float(f1_score(test["classe_criticidade"], pred, average="macro", zero_division=0))

    muito_alta_mask = test["classe_criticidade"] == "Muito_Alta"
    recall_ma = 0.0
    if muito_alta_mask.sum() > 0:
        recall_ma = float((pred[muito_alta_mask] == "Muito_Alta").mean())

    metrics = {"f1_macro": f1_macro, "recall_muito_alta": recall_ma}
    logger.info("Modelo criticidade — F1 macro: %.3f, Recall Muito Alta: %.3f", f1_macro, recall_ma)
    logger.info("\n%s", classification_report(test["classe_criticidade"], pred, zero_division=0))

    out_dir = MODELS_DIR / "criticidade"
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_model(str(out_dir / "model.cbm"))
    joblib.dump(feature_cols, out_dir / "feature_cols.joblib")

    return metrics
