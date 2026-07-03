"""Coletor de dados meteorológicos – INMET (estações automáticas)."""

import io
import logging
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd
import requests

from src.config import (
    ANO_FIM,
    ANO_INICIO,
    DADOS_BRUTOS,
    INMET_URL_TEMPLATE,
    RAIO_ESTACAO_KM,
)
from src.utils.geo import ponto_proximo_corredor_km
from src.utils.logging_setup import registrar_qualidade

def _carregar_corredor_osm() -> list[tuple[float, float]]:
    geojson = DADOS_BRUTOS / "osm" / "br101_rj_corredor.geojson"
    if not geojson.exists():
        return []
    import json

    data = json.loads(geojson.read_text(encoding="utf-8"))
    pontos: list[tuple[float, float]] = []
    for feat in data.get("features", []):
        for lon, lat in feat.get("geometry", {}).get("coordinates", []):
            pontos.append((lat, lon))
    return pontos


DIR_SAIDA = DADOS_BRUTOS / "meteorologia"
TIMEOUT = 600
NULL_VALUES = {-9999, -9999.0, 9999, 9999.0}


def _norm_key(key: str) -> str:
    key = unicodedata.normalize("NFKD", key.strip().lower())
    return key.encode("ascii", "ignore").decode("ascii")


def _parse_header(lines: list[str]) -> dict:
    meta: dict = {}
    for line in lines[:15]:
        if ";" not in line:
            continue
        key, _, val = line.partition(";")
        nk = _norm_key(key)
        val = val.strip()
        if "latitude" in nk:
            meta["latitude"] = float(val.replace(",", "."))
        elif "longitude" in nk:
            meta["longitude"] = float(val.replace(",", "."))
        elif "estacao" in nk:
            meta["estacao"] = val
        elif "codigo" in nk:
            meta["codigo_wmo"] = val
        elif nk.startswith("uf"):
            meta["uf"] = val
    return meta


def _parse_dataframe(content: str) -> pd.DataFrame:
    lines = content.splitlines()
    header_idx = next(
        (
            i
            for i, l in enumerate(lines)
            if ";" in l
            and ("data" in _norm_key(l.split(";")[0]) or l.lower().startswith("data"))
            and ("hora" in _norm_key(l) or "utc" in _norm_key(l))
        ),
        None,
    )
    if header_idx is None:
        return pd.DataFrame()

    meta = _parse_header(lines)
    df = pd.read_csv(
        io.StringIO("\n".join(lines[header_idx:])),
        sep=";",
        decimal=",",
        encoding="latin-1",
        low_memory=False,
    )
    df.columns = [_norm_key(c) for c in df.columns]

    rename = {}
    for col in list(df.columns):
        if "precipita" in col and "precipitacao" not in rename.values():
            rename[col] = "precipitacao"
        elif (
            "temperatura" in col
            and "orvalho" not in col
            and "max" not in col
            and "min" not in col
            and "temperatura" not in rename.values()
        ):
            rename[col] = "temperatura"
        elif "umidade" in col and "umidade" not in rename.values():
            rename[col] = "umidade"
        elif "vento" in col and "veloc" in col and "vento" not in rename.values():
            rename[col] = "vento"
        elif "press" in col and "max" not in col and "min" not in col and "pressao" not in rename.values():
            rename[col] = "pressao"
        elif col.startswith("data") and "data_ref" not in rename.values():
            rename[col] = "data_ref"
        elif "hora" in col and "hora_ref" not in rename.values():
            rename[col] = "hora_ref"
    df = df.rename(columns=rename)
    df = df.loc[:, ~df.columns.duplicated()]

    if "data_ref" in df.columns:
        hora = df["hora_ref"].astype(str).str.replace(" UTC", "").str.strip() if "hora_ref" in df.columns else "00:00"
        df["data_hora"] = pd.to_datetime(
            df["data_ref"].astype(str) + " " + hora.astype(str),
            errors="coerce",
        )

    for col in ("precipitacao", "temperatura", "umidade", "vento", "pressao"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df.loc[df[col].isin(NULL_VALUES), col] = pd.NA

    for k, v in meta.items():
        df[k] = v
    return df


def _baixar_ano(ano: int, destino: Path, logger: logging.Logger) -> bool:
    if destino.exists() and destino.stat().st_size > 1_000_000:
        return True
    url = INMET_URL_TEMPLATE.format(ano=ano)
    try:
        resp = requests.get(
            url,
            timeout=TIMEOUT,
            headers={"User-Agent": "ARTERIS-Coleta/1.0"},
            stream=True,
        )
        resp.raise_for_status()
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                f.write(chunk)
        return True
    except requests.RequestException as exc:
        logger.error("INMET %d: %s", ano, exc)
        return False


def coletar_meteorologia(
    logger: logging.Logger,
    corredor_pontos: list[tuple[float, float]] | None = None,
    ano_inicio: int = ANO_INICIO,
    ano_fim: int = ANO_FIM,
) -> Path:
    DIR_SAIDA.mkdir(parents=True, exist_ok=True)
    brutos = DIR_SAIDA / "brutos"
    brutos.mkdir(exist_ok=True)

    if corredor_pontos is None:
        corredor_pontos = _carregar_corredor_osm()

    frames: list[pd.DataFrame] = []
    estacoes_usadas: set[str] = set()
    anos_falha: list[int] = []

    for ano in range(ano_inicio, ano_fim + 1):
        zip_path = brutos / f"inmet_{ano}.zip"
        if not _baixar_ano(ano, zip_path, logger):
            anos_falha.append(ano)
            continue

        with zipfile.ZipFile(zip_path) as zf:
            rj_files = [n for n in zf.namelist() if "_RJ_" in n.upper() and n.upper().endswith(".CSV")]
            for fname in rj_files:
                content = zf.read(fname).decode("latin-1")
                meta = _parse_header(content.splitlines())
                lat, lon = meta.get("latitude"), meta.get("longitude")
                if lat is None or lon is None:
                    continue

                if corredor_pontos:
                    dist = ponto_proximo_corredor_km(lat, lon, corredor_pontos)
                    if dist > RAIO_ESTACAO_KM:
                        continue

                df = _parse_dataframe(content)
                if df.empty:
                    continue
                df["ano"] = ano
                frames.append(df)
                estacoes_usadas.add(meta.get("estacao", fname))

        logger.info(
            "INMET %d processado (%d estações acumuladas no raio)",
            ano,
            len(estacoes_usadas),
        )

    if not frames:
        # Sem corredor definido ainda: coletar todas RJ e filtrar depois
        if corredor_pontos is None:
            registrar_qualidade(
                logger,
                "INMET Meteorologia",
                "aviso",
                0,
                "Aguardando geometria OSM para filtro de 30 km",
            )
        else:
            registrar_qualidade(
                logger,
                "INMET Meteorologia",
                "falha",
                0,
                f"Nenhuma estação no raio de {RAIO_ESTACAO_KM} km",
            )
        return DIR_SAIDA / "meteorologia_vazio.parquet"

    df_final = pd.concat(frames, ignore_index=True)
    cols = [
        c
        for c in [
            "data_hora",
            "precipitacao",
            "temperatura",
            "umidade",
            "vento",
            "pressao",
            "estacao",
            "codigo_wmo",
            "latitude",
            "longitude",
            "uf",
            "ano",
        ]
        if c in df_final.columns
    ]
    saida = DIR_SAIDA / "meteorologia_br101_rj.parquet"
    df_final[cols].to_parquet(saida, index=False)

    registrar_qualidade(
        logger,
        "INMET Meteorologia",
        "ok" if not anos_falha else "parcial",
        len(df_final),
        f"Estações: {len(estacoes_usadas)}. Raio: {RAIO_ESTACAO_KM} km",
        fonte_url="https://portal.inmet.gov.br/dadoshistoricos",
        anos_falha=anos_falha,
        estacoes=list(estacoes_usadas),
    )
    return saida
