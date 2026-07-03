"""Coletor de infraestrutura rodoviária – DNIT (SNV / jurisdição de vias)."""

import logging
from pathlib import Path

import pandas as pd
import requests

from src.config import BR, DADOS_BRUTOS, DNIT_SNV_URL, KM_MAX, KM_MIN, UF
from src.utils.logging_setup import registrar_qualidade

DIR_SAIDA = DADOS_BRUTOS / "infraestrutura"
TIMEOUT = 120


def _normalizar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [
        str(c).strip().lower()
        .replace(" ", "_")
        .replace("ã", "a")
        .replace("ç", "c")
        .replace("ó", "o")
        .replace("í", "i")
        .replace("é", "e")
        for c in df.columns
    ]
    return df


def _filtrar_br101(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    df = df.loc[:, ~df.columns.duplicated()]

    br_col = next((c for c in df.columns if c in ("br", "rodovia", "sg_rodovia")), None)
    uf_col = next((c for c in df.columns if c in ("uf", "sg_uf")), None)
    ki = next((c for c in df.columns if "km_inic" in c or c == "km_i"), None)
    kf = next((c for c in df.columns if "km_fim" in c or c == "km_f"), None)

    if br_col:
        df["_br"] = pd.to_numeric(df[br_col], errors="coerce")
    else:
        df["_br"] = BR

    if uf_col:
        df["_uf"] = df[uf_col].astype(str).str.upper().str.strip()
    else:
        df["_uf"] = UF

    if ki and kf:
        df["_ki"] = pd.to_numeric(df[ki], errors="coerce")
        df["_kf"] = pd.to_numeric(df[kf], errors="coerce")
        mask = (
            (df["_br"] == BR)
            & (df["_uf"] == UF)
            & (df["_kf"] >= KM_MIN)
            & (df["_ki"] <= KM_MAX)
        )
    else:
        mask = (df["_br"] == BR) & (df["_uf"] == UF)

    out = df.loc[mask].drop(columns=[c for c in ("_br", "_uf", "_ki", "_kf") if c in df.columns], errors="ignore")
    return out.reset_index(drop=True)


def coletar_infraestrutura(logger: logging.Logger) -> Path:
    DIR_SAIDA.mkdir(parents=True, exist_ok=True)
    destino_xls = DIR_SAIDA / "snv_jurisdicao_vias.xls"

    try:
        if not destino_xls.exists():
            resp = requests.get(DNIT_SNV_URL, timeout=TIMEOUT)
            resp.raise_for_status()
            destino_xls.write_bytes(resp.content)

        df = pd.read_excel(destino_xls, engine="xlrd", header=2)
        df.columns = [str(c).strip() for c in df.columns]
        df = df.rename(
            columns={
                "km inicial": "km_inicial",
                "km final": "km_final",
                "Tipo de trecho": "tipo_pista",
                "Superfície": "pavimento",
                "Extensão": "extensao_km",
                "UF": "uf",
                "BR": "br",
            }
        )
        df_filtrado = _filtrar_br101(df)

        rename_map = {}
        for col in df_filtrado.columns:
            cl = col.lower()
            if "tipo" in cl and "pista" in cl:
                rename_map[col] = "tipo_pista"
            elif "faixa" in cl:
                rename_map[col] = "quantidade_faixas"
            elif "pavimento" in cl or "superficie" in cl:
                rename_map[col] = "pavimento"
        df_filtrado = df_filtrado.rename(columns=rename_map)

        saida = DIR_SAIDA / "infraestrutura_br101_rj.parquet"
        df_filtrado.to_parquet(saida, index=False)

        registrar_qualidade(
            logger,
            "DNIT SNV",
            "ok",
            len(df_filtrado),
            "Malha rodoviária federal filtrada BR-101/RJ",
            fonte_url="https://servicos.dnit.gov.br/dadosabertos/",
            colunas=list(df_filtrado.columns[:20]),
        )
        return saida

    except Exception as exc:
        logger.error("DNIT: %s", exc)
        registrar_qualidade(
            logger,
            "DNIT SNV",
            "falha",
            0,
            str(exc),
            fonte_url=DNIT_SNV_URL,
        )
        raise
