"""Coletor de acidentes rodoviários – PRF (dados abertos)."""

import io
import logging
import re
import zipfile
from pathlib import Path

import pandas as pd
import requests

from src.config import (
    ANO_FIM,
    ANO_INICIO,
    BR,
    DADOS_BRUTOS,
    KM_MAX,
    KM_MIN,
    PRF_COLUNAS,
    PRF_DRIVE_IDS,
    UF,
)
from src.utils.logging_setup import registrar_qualidade

DIR_SAIDA = DADOS_BRUTOS / "acidentes"
TIMEOUT = 300


def _url_drive(file_id: str) -> str:
    return f"https://drive.google.com/uc?export=download&id={file_id}"


def _baixar_zip(file_id: str, destino: Path, logger: logging.Logger) -> bool:
    if destino.exists() and destino.stat().st_size > 1000:
        logger.info("ZIP PRF já existe: %s", destino.name)
        return True
    try:
        resp = requests.get(_url_drive(file_id), timeout=TIMEOUT, stream=True)
        resp.raise_for_status()
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                f.write(chunk)
        return True
    except requests.RequestException as exc:
        logger.error("Falha ao baixar PRF %s: %s", destino.name, exc)
        return False


def _ler_csv_zip(zip_path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(zip_path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        raw = zf.read(csv_name)
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return pd.read_csv(io.BytesIO(raw), sep=";", encoding=enc, low_memory=False)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(io.BytesIO(raw), sep=";", encoding="latin-1", low_memory=False)


def _filtrar_trecho(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["br"] = pd.to_numeric(df["br"], errors="coerce")
    df["km"] = pd.to_numeric(df["km"], errors="coerce")
    for col in ("latitude", "longitude", "mortos", "feridos_graves", "feridos_leves"):
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col].astype(str).str.replace(",", "."),
                errors="coerce",
            )
    mask = (
        (df["uf"].astype(str).str.upper() == UF)
        & (df["br"] == BR)
        & (df["km"] >= KM_MIN)
        & (df["km"] <= KM_MAX)
    )
    cols = [c for c in PRF_COLUNAS if c in df.columns]
    return df.loc[mask, cols].reset_index(drop=True)


def coletar_acidentes(
    logger: logging.Logger,
    ano_inicio: int = ANO_INICIO,
    ano_fim: int = ANO_FIM,
) -> Path:
    DIR_SAIDA.mkdir(parents=True, exist_ok=True)
    brutos_dir = DIR_SAIDA / "brutos"
    brutos_dir.mkdir(exist_ok=True)

    frames: list[pd.DataFrame] = []
    anos_falha: list[int] = []

    for ano in range(ano_inicio, min(ano_fim, max(PRF_DRIVE_IDS)) + 1):
        file_id = PRF_DRIVE_IDS.get(ano)
        if not file_id:
            logger.warning("Sem ID Google Drive para ano %d", ano)
            anos_falha.append(ano)
            continue

        zip_path = brutos_dir / f"acidentes_{ano}.zip"
        if not _baixar_zip(file_id, zip_path, logger):
            anos_falha.append(ano)
            continue

        try:
            df_ano = _ler_csv_zip(zip_path)
            df_filtrado = _filtrar_trecho(df_ano)
            df_filtrado["ano"] = ano
            parquet_ano = DIR_SAIDA / f"acidentes_br101_rj_{ano}.parquet"
            df_filtrado.to_parquet(parquet_ano, index=False)
            frames.append(df_filtrado)
            logger.info("PRF %d: %d registros no trecho", ano, len(df_filtrado))
        except Exception as exc:
            logger.error("Erro ao processar PRF %d: %s", ano, exc)
            anos_falha.append(ano)

    if not frames:
        registrar_qualidade(
            logger,
            "PRF Acidentes",
            "falha",
            0,
            f"Nenhum ano coletado. Falhas: {anos_falha}",
        )
        raise RuntimeError("Coleta PRF sem dados")

    df_final = pd.concat(frames, ignore_index=True)
    saida = DIR_SAIDA / "acidentes_br101_rj_2010_2025.parquet"
    df_final.to_parquet(saida, index=False)

    # Qualidade: registros sem coordenadas
    sem_coords = df_final["latitude"].isna().sum() + (df_final["latitude"] == 0).sum()
    registrar_qualidade(
        logger,
        "PRF Acidentes",
        "ok" if not anos_falha else "parcial",
        len(df_final),
        f"Anos coletados: {ano_inicio}-{ano_fim}. Falhas: {anos_falha or 'nenhuma'}",
        fonte_url="https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf",
        anos_falha=anos_falha,
        registros_sem_coordenadas=int(sem_coords),
        municipios_unicos=int(df_final["municipio"].nunique()),
    )
    return saida
