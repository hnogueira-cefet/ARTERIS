"""Configurações do projeto Smart Sustainable Highways."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
ML_DIR = ROOT_DIR / "machine_learning"
DADOS_PROCESSADOS = ROOT_DIR / "dados_brutos" / "processados"
ARTIFACTS_DIR = ML_DIR / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"

BR = 101
UF = "RJ"
KM_MIN = 0.0
KM_MAX = 320.1
SEGMENTO_KM = 5
ANO_INICIO = 2010
ANO_FIM = 2025

DATASET_PARQUET = DADOS_PROCESSADOS / "br101_rj_segmentos_5km.parquet"

CLASSES_CRITICIDADE = ["Baixa", "Media", "Alta", "Muito_Alta"]

SENSORES_IOT = [
    "radar_inteligente",
    "sensor_meteorologico",
    "sensor_estrutural",
    "camera_ia",
    "sensor_vibracao",
    "monitor_ponte",
]

FEATURES_NUMERICAS = [
    "acidentes",
    "mortos",
    "feridos_graves",
    "chuva_media",
    "temperatura_media",
    "vdm",
    "velocidade_media",
    "qtd_pontes",
    "qtd_tuneis",
    "acidentes_lag1",
    "acidentes_media_3a",
    "mortos_lag1",
    "taxa_mortalidade",
    "taxa_gravidade",
    "acidentes_por_vdm",
    "densidade_estrutural",
]

FEATURES_CATEGORICAS = ["tipo_pista"]

MLFLOW_TRACKING_URI = "http://localhost:5000"
MLFLOW_EXPERIMENT_ACIDENTES = "ssh-acidentes"
MLFLOW_EXPERIMENT_CRITICIDADE = "ssh-criticidade"
MLFLOW_EXPERIMENT_PAVIMENTO = "ssh-pavimento"
MLFLOW_EXPERIMENT_IOT = "ssh-iot"

CUSTO_SENSOR_BRL = {
    "radar_inteligente": 180_000,
    "sensor_meteorologico": 45_000,
    "sensor_estrutural": 75_000,
    "camera_ia": 120_000,
    "sensor_vibracao": 35_000,
    "monitor_ponte": 95_000,
}

FATOR_EFICACIA_IOT = {
    "radar_inteligente": 0.15,
    "sensor_meteorologico": 0.08,
    "sensor_estrutural": 0.05,
    "camera_ia": 0.12,
    "sensor_vibracao": 0.06,
    "monitor_ponte": 0.05,
}

TRADUCAO_FEATURES = {
    "mortos_lag1": "número de mortos no ano anterior",
    "acidentes_media_3a": "média de acidentes nos últimos 3 anos",
    "acidentes": "elevado número de acidentes",
    "mortos": "alto número de mortos",
    "vdm": "elevado volume diário médio de tráfego",
    "chuva_media": "incidência recorrente de chuva",
    "qtd_pontes": "presença de pontes",
    "qtd_tuneis": "presença de túneis",
    "taxa_mortalidade": "elevada taxa de mortalidade",
    "indice_degradacao": "degradação avançada do pavimento",
    "densidade_estrutural": "alta densidade de estruturas viárias",
    "tipo_pista": "tipo de pista",
    "feridos_graves": "elevado número de feridos graves",
    "temperatura_media": "temperatura média elevada",
}
