"""Coletor de dados de tráfego – ANTT (Autopista Fluminense)."""

import logging
from pathlib import Path

import pandas as pd
import requests

from src.config import ANTT_RADAR_MENSAL_URL, ANTT_SAT_MENSAL_URL, ANTT_SAT_URL, DADOS_BRUTOS
from src.utils.logging_setup import registrar_qualidade

DIR_SAIDA = DADOS_BRUTOS / "trafego"
TIMEOUT = 300

COLUNAS_ANTT = [
    "concessionaria",
    "identificador",
    "rodovia",
    "uf",
    "km_m",
    "municipio",
    "tipo_de_pista",
    "latitude",
    "longitude",
    "data_de_passagem",
    "sentido_da_passagem",
    "faixa_da_passagem",
    "faixa_de_velocidade",
    "tipo_de_veiculo",
    "volume_total",
]

SPEED_MAP = {
    "<= 20 KM/h": 10,
    "21 - 50 KM/h": 35,
    "51 - 80 KM/h": 65,
    "81 - 100 K": 90,
    "81 - 100 KM/h": 90,
    "101 - 120 KM/h": 110,
    "121 - 140 KM/h": 130,
    "141 - 160 ": 150,
    "141 - 160 KM/h": 150,
    "> 160 KM/h": 170,
}


def _baixar_csv(url: str, destino: Path, header: bool | None = True) -> pd.DataFrame:
    if not destino.exists():
        resp = requests.get(url, timeout=TIMEOUT)
        resp.raise_for_status()
        destino.write_bytes(resp.content)
    kwargs: dict = {"sep": ";", "low_memory": False}
    if header is False:
        kwargs["header"] = None
        kwargs["names"] = COLUNAS_ANTT
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return pd.read_csv(destino, encoding=enc, **kwargs)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(destino, encoding="latin-1", **kwargs)


def _normalizar(df: pd.DataFrame, fonte: str) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    col_map = {
        "km_m": "km",
        "data_de_passagem": "data",
        "faixa_de_velocidade": "faixa_velocidade",
        "tipo_de_veiculo": "tipo_veiculo",
        "volume_total": "volume",
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

    if "km" in df.columns:
        df["km"] = pd.to_numeric(df["km"], errors="coerce")
    if "latitude" in df.columns:
        df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    if "longitude" in df.columns:
        df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce")

    if "data" in df.columns:
        serie = df["data"].astype(str)
        if serie.str.match(r"\d{2}/\d{4}").any():
            parts = serie.str.split("/", expand=True)
            df["mes"] = pd.to_numeric(parts[0], errors="coerce")
            df["ano"] = pd.to_numeric(parts[1], errors="coerce")
            df["data"] = serie
        else:
            dt = pd.to_datetime(df["data"], dayfirst=True, errors="coerce")
            df["ano"] = dt.dt.year
            df["mes"] = dt.dt.month
            df["data"] = dt.dt.strftime("%Y-%m-%d")

    if "faixa_velocidade" in df.columns:
        df["velocidade_estimada"] = df["faixa_velocidade"].map(SPEED_MAP)

    df["fonte"] = fonte
    return df


def coletar_trafego(logger: logging.Logger) -> Path:
    DIR_SAIDA.mkdir(parents=True, exist_ok=True)
    frames = []

    try:
        df_sat = _baixar_csv(ANTT_SAT_URL, DIR_SAIDA / "volume_sat_af.csv")
        frames.append(_normalizar(df_sat, "SAT"))

        df_sat_m = _baixar_csv(ANTT_SAT_MENSAL_URL, DIR_SAIDA / "volume_sat_af_mensal.csv")
        frames.append(_normalizar(df_sat_m, "SAT_MENSAL"))

        df_radar = _baixar_csv(
            ANTT_RADAR_MENSAL_URL,
            DIR_SAIDA / "volume_radar_af_mensal.csv",
            header=False,
        )
        frames.append(_normalizar(df_radar, "RADAR_MENSAL"))

        df_final = pd.concat(frames, ignore_index=True)
        saida = DIR_SAIDA / "trafego_autopista_fluminense.parquet"
        df_final.to_parquet(saida, index=False)

        equipamentos = int(df_final.get("identificador", df_final.get("concessionaria", pd.Series())).nunique())
        registrar_qualidade(
            logger,
            "ANTT Tráfego",
            "ok",
            len(df_final),
            f"Equipamentos/concessões: {equipamentos}",
            fonte_url="https://dados.antt.gov.br",
            fontes=["volume-sat", "volume-radar"],
        )
        return saida

    except Exception as exc:
        logger.error("ANTT: %s", exc)
        registrar_qualidade(logger, "ANTT Tráfego", "falha", 0, str(exc))
        raise
