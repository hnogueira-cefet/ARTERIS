"""Treina todos os modelos SSH e registra no MLflow."""

import logging
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from machine_learning.src.config import (
    FEATURES_CATEGORICAS,
    FEATURES_NUMERICAS,
    MLFLOW_EXPERIMENT_ACIDENTES,
    MLFLOW_EXPERIMENT_CRITICIDADE,
    MLFLOW_EXPERIMENT_IOT,
    MLFLOW_EXPERIMENT_PAVIMENTO,
    MODELS_DIR,
    SENSORES_IOT,
)
from machine_learning.src.features.engineering import (
    carregar_dataset,
    criar_features,
    criar_target_criticidade,
    criar_target_iot,
    criar_target_pavimento,
    split_temporal,
)
from machine_learning.src.models.acidentes import treinar_modelo_acidentes
from machine_learning.src.models.criticidade import treinar_modelo_criticidade
from machine_learning.src.models.iot import treinar_modelo_iot
from machine_learning.src.models.pavimento import treinar_modelo_pavimento

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def preparar_dados():
    df = carregar_dataset()
    df = criar_features(df)
    df = criar_target_criticidade(df)
    df = criar_target_pavimento(df)
    df = criar_target_iot(df)
    return df


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    df = preparar_dados()
    train, val, test = split_temporal(df)

    feature_cols = [c for c in FEATURES_NUMERICAS if c in df.columns] + FEATURES_CATEGORICAS

    logger.info("Treinando modelo de acidentes...")
    metrics_acc = treinar_modelo_acidentes(train, val, test, feature_cols)

    logger.info("Treinando modelo de criticidade...")
    metrics_crit = treinar_modelo_criticidade(train, val, test, feature_cols)

    logger.info("Treinando modelo de pavimento...")
    metrics_pav = treinar_modelo_pavimento(train, val, test, feature_cols)

    logger.info("Treinando modelo de recomendação IoT...")
    metrics_iot = treinar_modelo_iot(train, val, test, feature_cols)

    logger.info("=== Resumo de métricas ===")
    logger.info("Acidentes: %s", metrics_acc)
    logger.info("Criticidade: %s", metrics_crit)
    logger.info("Pavimento: %s", metrics_pav)
    logger.info("IoT: %s", metrics_iot)
    logger.info("Modelos salvos em %s", MODELS_DIR)


if __name__ == "__main__":
    main()
