"""Consolidação dos dados brutos em segmentos de 5 km – dataset Parquet único."""

import json
import logging
from pathlib import Path

import pandas as pd

from src.config import (
    BR,
    DADOS_BRUTOS,
    KM_MAX,
    KM_MIN,
    PROCESSADOS_DIR,
    SCHEMA_COLUNAS,
    SEGMENTO_KM,
)
from src.utils.geo import gerar_segmentos, km_para_segmento
from src.utils.logging_setup import registrar_qualidade


def _atribuir_segmento(km: float) -> tuple[str, float, float]:
    ki, kf = km_para_segmento(km, SEGMENTO_KM)
    return f"BR101_RJ_{int(ki):03d}_{int(kf):03d}", ki, kf


def _agregar_acidentes(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["trecho_id", "ano", "acidentes", "mortos", "feridos_graves"])

    df = pd.read_parquet(path)
    df["km"] = pd.to_numeric(df["km"], errors="coerce")
    df["ano"] = pd.to_numeric(df.get("ano", pd.to_datetime(df["data_inversa"], errors="coerce").dt.year), errors="coerce")

    seg = df["km"].apply(lambda k: _atribuir_segmento(k) if pd.notna(k) else (None, None, None))
    df["trecho_id"] = seg.apply(lambda x: x[0])
    df["km_inicio"] = seg.apply(lambda x: x[1])
    df["km_fim"] = seg.apply(lambda x: x[2])

    agg = (
        df.groupby(["trecho_id", "ano"], dropna=False)
        .agg(
            acidentes=("trecho_id", "count"),
            mortos=("mortos", "sum"),
            feridos_graves=("feridos_graves", "sum"),
        )
        .reset_index()
    )
    return agg


def _agregar_meteorologia(path: Path, anos: list[int]) -> pd.DataFrame:
    if not path.exists() or path.name == "meteorologia_vazio.parquet":
        rows = []
        for seg in gerar_segmentos(KM_MIN, KM_MAX, SEGMENTO_KM):
            for ano in anos:
                rows.append({"trecho_id": seg["trecho_id"], "ano": ano, "chuva_media": None, "temperatura_media": None})
        return pd.DataFrame(rows)

    df = pd.read_parquet(path)
    df["ano"] = pd.to_numeric(df["ano"], errors="coerce")
    agg = (
        df.groupby("ano")
        .agg(
            chuva_media=("precipitacao", "mean"),
            temperatura_media=("temperatura", "mean"),
        )
        .reset_index()
    )

    # Distribuir média anual para todos os segmentos (estações cobrem o corredor)
    segmentos = gerar_segmentos(KM_MIN, KM_MAX, SEGMENTO_KM)
    rows = []
    for seg in segmentos:
        for _, row in agg.iterrows():
            rows.append(
                {
                    "trecho_id": seg["trecho_id"],
                    "ano": int(row["ano"]),
                    "chuva_media": row["chuva_media"],
                    "temperatura_media": row["temperatura_media"],
                }
            )
    return pd.DataFrame(rows)


def _agregar_trafego(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["trecho_id", "ano", "vdm", "velocidade_media"])

    df = pd.read_parquet(path)
    if "km" not in df.columns:
        return pd.DataFrame(columns=["trecho_id", "ano", "vdm", "velocidade_media"])

    df["km"] = pd.to_numeric(df["km"], errors="coerce")
    df = df.dropna(subset=["km", "ano"])

    seg = df["km"].apply(lambda k: _atribuir_segmento(k))
    df["trecho_id"] = seg.apply(lambda x: x[0])

    vol_col = "volume" if "volume" in df.columns else None
    if vol_col is None:
        return pd.DataFrame(columns=["trecho_id", "ano", "vdm", "velocidade_media"])

    agg = (
        df.groupby(["trecho_id", "ano"])
        .agg(
            vdm=(vol_col, "sum"),
            velocidade_media=("velocidade_estimada", "mean"),
        )
        .reset_index()
    )
    # Normalizar VDM: soma mensal -> média diária aproximada
    if "mes" in df.columns:
        meses = df.groupby(["trecho_id", "ano"])["mes"].nunique().reset_index(name="n_meses")
        agg = agg.merge(meses, on=["trecho_id", "ano"], how="left")
        agg["vdm"] = agg["vdm"] / agg["n_meses"].clip(lower=1) / 30
        agg = agg.drop(columns=["n_meses"])
    return agg


def _agregar_infraestrutura(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["trecho_id", "tipo_pista", "faixas"])

    df = pd.read_parquet(path)
    ki = next((c for c in df.columns if c == "km_inicial"), None)
    kf = next((c for c in df.columns if c == "km_final"), None)
    if not ki or not kf:
        return pd.DataFrame(columns=["trecho_id", "tipo_pista", "faixas"])

    df[ki] = pd.to_numeric(df[ki], errors="coerce")
    df[kf] = pd.to_numeric(df[kf], errors="coerce")

    rows = []
    for seg in gerar_segmentos(KM_MIN, KM_MAX, SEGMENTO_KM):
        s_ki, s_kf = seg["km_inicio"], seg["km_fim"]
        match = df[(df[ki] < s_kf) & (df[kf] > s_ki)]
        tipo = match["tipo_pista"].mode().iloc[0] if "tipo_pista" in match.columns and not match.empty else None
        faixas = match["quantidade_faixas"].mode().iloc[0] if "quantidade_faixas" in match.columns and not match.empty else None
        rows.append({"trecho_id": seg["trecho_id"], "tipo_pista": tipo, "faixas": faixas})
    return pd.DataFrame(rows)


def _agregar_osm(vias_path: Path, elem_path: Path, segmentos: list[dict]) -> pd.DataFrame:
    rows = []
    df_elem = pd.read_parquet(elem_path) if elem_path.exists() else pd.DataFrame()
    df_vias = pd.read_parquet(vias_path) if vias_path.exists() else pd.DataFrame()

    geom_por_seg = {}
    for seg in segmentos:
        tid = seg["trecho_id"]
        # Geometria representativa: primeira via OSM disponível
        geom = df_vias["geometria"].iloc[0] if not df_vias.empty and "geometria" in df_vias.columns else None
        geom_por_seg[tid] = geom

        pontes = tuneis = intersecoes = 0
        if not df_elem.empty:
            # Atribuição simplificada por ordem de latitude (proxy até haver km OSM)
            lat_min = -23.05 + (seg["km_inicio"] / KM_MAX) * 1.6
            lat_max = -23.05 + (seg["km_fim"] / KM_MAX) * 1.6
            sub = df_elem[
                (df_elem["latitude"] >= min(lat_min, lat_max))
                & (df_elem["latitude"] <= max(lat_min, lat_max))
            ]
            pontes = int((sub["tipo"] == "ponte").sum())
            tuneis = int((sub["tipo"] == "tunel").sum())
            intersecoes = int((sub["tipo"] == "intersecao").sum())

        rows.append(
            {
                "trecho_id": tid,
                "geometria": geom_por_seg[tid],
                "pontes": pontes,
                "tuneis": tuneis,
                "intersecoes": intersecoes,
                "latitude": seg.get("latitude"),
                "longitude": seg.get("longitude"),
            }
        )
    return pd.DataFrame(rows)


def consolidar_dataset(logger: logging.Logger) -> Path:
    PROCESSADOS_DIR.mkdir(parents=True, exist_ok=True)

    segmentos = gerar_segmentos(KM_MIN, KM_MAX, SEGMENTO_KM)
    anos = list(range(2010, 2026))

    acidentes_path = DADOS_BRUTOS / "acidentes" / "acidentes_br101_rj_2010_2025.parquet"
    meteo_path = DADOS_BRUTOS / "meteorologia" / "meteorologia_br101_rj.parquet"
    trafego_path = DADOS_BRUTOS / "trafego" / "trafego_autopista_fluminense.parquet"
    infra_path = DADOS_BRUTOS / "infraestrutura" / "infraestrutura_br101_rj.parquet"
    osm_vias = DADOS_BRUTOS / "osm" / "osm_br101_vias.parquet"
    osm_elem = DADOS_BRUTOS / "osm" / "osm_br101_elementos.parquet"

    agg_acid = _agregar_acidentes(acidentes_path)
    agg_meteo = _agregar_meteorologia(meteo_path, anos)
    agg_traf = _agregar_trafego(trafego_path)
    agg_infra = _agregar_infraestrutura(infra_path)
    agg_osm = _agregar_osm(osm_vias, osm_elem, segmentos)

    # Base: todos os segmentos × anos
    base_rows = []
    for seg in segmentos:
        for ano in anos:
            base_rows.append(
                {
                    "trecho_id": seg["trecho_id"],
                    "br": BR,
                    "km_inicio": seg["km_inicio"],
                    "km_fim": seg["km_fim"],
                    "ano": ano,
                }
            )
    df = pd.DataFrame(base_rows)

    df = df.merge(agg_acid, on=["trecho_id", "ano"], how="left")
    df = df.merge(agg_meteo, on=["trecho_id", "ano"], how="left")
    df = df.merge(agg_traf, on=["trecho_id", "ano"], how="left")
    df = df.merge(agg_infra, on="trecho_id", how="left")
    df = df.merge(agg_osm, on="trecho_id", how="left", suffixes=("", "_osm"))

    # Centróides por segmento a partir dos acidentes georreferenciados
    if acidentes_path.exists():
        acid = pd.read_parquet(acidentes_path)
        acid["km"] = pd.to_numeric(acid["km"], errors="coerce")
        acid["trecho_id"] = acid["km"].apply(
            lambda k: _atribuir_segmento(k)[0] if pd.notna(k) else None
        )
        seg_coords = (
            acid.dropna(subset=["trecho_id", "latitude", "longitude"])
            .groupby("trecho_id")
            .agg(latitude=("latitude", "median"), longitude=("longitude", "median"))
            .reset_index()
        )
        df = df.drop(columns=["latitude", "longitude"], errors="ignore").merge(
            seg_coords, on="trecho_id", how="left"
        )

    for col in ("acidentes", "mortos", "feridos_graves", "vdm"):
        if col in df.columns:
            df[col] = df[col].fillna(0)

    # Garantir schema final
    for col in SCHEMA_COLUNAS:
        if col not in df.columns:
            df[col] = None

    df = df[SCHEMA_COLUNAS]
    saida = PROCESSADOS_DIR / "br101_rj_segmentos_5km.parquet"
    df.to_parquet(saida, index=False)

    # Também exportar CSV de amostra para inspeção
    amostra = PROCESSADOS_DIR / "br101_rj_segmentos_5km_amostra.csv"
    df.head(100).to_csv(amostra, index=False)

    completude = {
        col: float(df[col].notna().mean()) for col in SCHEMA_COLUNAS if col not in ("geometria",)
    }
    registrar_qualidade(
        logger,
        "Dataset Consolidado",
        "ok",
        len(df),
        f"Segmentos: {len(segmentos)}, anos: {len(anos)}, linhas: {len(df)}",
        arquivo=str(saida),
        completude_colunas=completude,
        crs="EPSG:4326 (WGS84)",
    )
    logger.info("Dataset consolidado salvo em %s (%d linhas)", saida, len(df))
    return saida
