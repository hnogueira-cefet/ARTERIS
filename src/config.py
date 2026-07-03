"""Configurações do trecho BR-101/RJ – Arteris Fluminense."""

from pathlib import Path

# Diretórios
ROOT_DIR = Path(__file__).resolve().parent.parent
DADOS_BRUTOS = ROOT_DIR / "dados_brutos"
LOG_DIR = DADOS_BRUTOS / "logs"
PROCESSADOS_DIR = DADOS_BRUTOS / "processados"

# Escopo geográfico – concessão Autopista Fluminense
BR = 101
UF = "RJ"
KM_MIN = 0.0
KM_MAX = 320.1  # Niterói (Ponte Costa e Silva) ↔ divisa RJ/ES
SEGMENTO_KM = 5
ANO_INICIO = 2010
ANO_FIM = 2025
RAIO_ESTACAO_KM = 30

# Bounding box aproximado do corredor BR-101/RJ (WGS84)
BBOX = {
    "min_lat": -23.05,
    "max_lat": -21.45,
    "min_lon": -43.15,
    "max_lon": -40.45,
}

# PRF – Google Drive (agrupados por ocorrência)
PRF_DRIVE_IDS = {
    2007: "1EFpZF5F6cB0DOHd2Uxnj7X948WE69a8e",
    2008: "1_OSeHlyKJw8cIhMS_JzSg1RlYX8k6vSG",
    2009: "1qkVatg0pC_zosuBs0NCSgEXDJvBbnTYC",
    2010: "1_yU6FRh8M7USjiChQwyF20NtY48GTmEX",
    2011: "1HHhgLF-kSR6Gde2qOaTXL3T5ieD33hpG",
    2012: "18Yz2prqKSLthrMmW-73vrOiDmKTCL6xE",
    2013: "1p_7lw9RzkINfscYAZSmc-Z9Ci4ZPJyEr",
    2014: "1FpF5wTBsRDkEhLm3z2g8XDiXr9SO9Uk8",
    2015: "1DyqR5FFcwGsamSag-fGm13feQt0Y-3Da",
    2016: "16qooQl_ySoW61CrtsBbreBVNPYlEkoYm",
    2017: "1HPLWt5f_l4RIX3tKjI4tUXyZOev52W0N",
    2018: "1cM4IgGMIiR-u4gBIH5IEe3DcvBvUzedi",
    2019: "1pN3fn2wY34GH6cY-gKfbxRJJBFE0lb_l",
    2020: "1esu6IiH5TVTxFoedv6DBGDd01Gvi8785",
    2021: "12xH8LX9aN2gObR766YN3cMcuycwyCJDz",
    2022: "1PRQjuV5gOn_nn6UNvaJyVURDIfbSAK4-",
    2023: "1-WO3SfNrwwZ5_l7fRTiwBKRw7mi1-HUq",
    2024: "14lB0vqMFkaZj8HZ44b0njYgxs9nAN8KO",
    2025: "1-G3MdmHBt6CprDwcW99xxC4BZ2DU5ryR",
    2026: "1A3IirNm0AzRaSosA1IS94DOVmvKsn0Ol",
}

PRF_COLUNAS = [
    "data_inversa",
    "horario",
    "uf",
    "br",
    "km",
    "municipio",
    "latitude",
    "longitude",
    "causa_acidente",
    "tipo_acidente",
    "classificacao_acidente",
    "mortos",
    "feridos_graves",
    "feridos_leves",
    "condicao_metereologica",
    "fase_dia",
    "tipo_pista",
    "tracado_via",
    "uso_solo",
]

# INMET
INMET_URL_TEMPLATE = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{ano}.zip"

# DNIT SNV (jurisdição de vias – versão mais recente em CSV)
DNIT_SNV_URL = (
    "https://servicos.dnit.gov.br/dadosabertos/dataset/fb78d7a5-3883-4ce8-a29e-7bcc8cf1c8c7"
    "/resource/393c3c66-7db2-48e4-a2ea-8d59c303483a/download/snv_202407a.xls"
)

# ANTT – Autopista Fluminense
ANTT_SAT_URL = (
    "https://dados.antt.gov.br/dataset/aed27116-0c17-4eba-8e06-3fbe824cfed5"
    "/resource/53725139-5f18-4837-a291-7bd7446c498a/download/volume-sat-af.csv"
)
ANTT_SAT_MENSAL_URL = (
    "https://dados.antt.gov.br/dataset/aed27116-0c17-4eba-8e06-3fbe824cfed5"
    "/resource/2789ddd0-8e2d-4266-8155-74d944d401c1/download/volume-sat-af_mensal_consolidado.csv"
)
ANTT_RADAR_MENSAL_URL = (
    "https://dados.antt.gov.br/dataset/269aebaa-05e7-4d76-a105-408f12bf4094"
    "/resource/9c3c97c5-c9ae-42fb-85eb-1de8858397fd/download/volume-radar-af_mensal_consolidado.csv"
)

# Overpass API
OVERPASS_URL = "https://overpass-api.de/api/interpreter"

SCHEMA_COLUNAS = [
    "trecho_id",
    "br",
    "km_inicio",
    "km_fim",
    "latitude",
    "longitude",
    "acidentes",
    "mortos",
    "feridos_graves",
    "chuva_media",
    "temperatura_media",
    "vdm",
    "velocidade_media",
    "tipo_pista",
    "faixas",
    "geometria",
    "pontes",
    "tuneis",
    "ano",
]
