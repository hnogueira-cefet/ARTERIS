"""Coletor de geometria e rede viária – OpenStreetMap (Overpass API)."""

import json
import logging
from pathlib import Path

import pandas as pd
import requests

from src.config import BBOX, BR, DADOS_BRUTOS, OVERPASS_URL
from src.utils.logging_setup import registrar_qualidade

DIR_SAIDA = DADOS_BRUTOS / "osm"
TIMEOUT = 180


def _query_overpass(query: str) -> dict:
    resp = requests.post(
        OVERPASS_URL,
        data={"data": query},
        timeout=TIMEOUT,
        headers={"User-Agent": "ARTERIS-Coleta-BR101/1.0"},
    )
    resp.raise_for_status()
    return resp.json()


def _montar_query_br101() -> str:
    return f"""
[out:json][timeout:120];
(
  way["highway"]["ref"~"^(BR-)?{BR}$"]({BBOX['min_lat']},{BBOX['min_lon']},{BBOX['max_lat']},{BBOX['max_lon']});
  way["highway"]["ref"~"^(BR-)?{BR};"]({BBOX['min_lat']},{BBOX['min_lon']},{BBOX['max_lat']},{BBOX['max_lon']});
);
out geom;
"""


def _montar_query_elementos() -> str:
    return f"""
[out:json][timeout:120];
way["highway"]["ref"~"BR-?{BR}"]({BBOX['min_lat']},{BBOX['min_lon']},{BBOX['max_lat']},{BBOX['max_lon']})->.br101;
(
  node(around.br101:200)["highway"="motorway_junction"];
  way(around.br101:150)["bridge"="yes"];
  way(around.br101:150)["tunnel"="yes"];
);
out center;
"""


def _extrair_geometria(elements: list[dict]) -> tuple[list[dict], list[tuple[float, float]]]:
    vias = []
    pontos_corredor: list[tuple[float, float]] = []

    for el in elements:
        if el.get("type") != "way":
            continue
        tags = el.get("tags", {})
        geom = el.get("geometry", [])
        if not geom:
            continue

        coords = [[p["lon"], p["lat"]] for p in geom]
        for p in geom:
            pontos_corredor.append((p["lat"], p["lon"]))

        vias.append(
            {
                "osm_id": el.get("id"),
                "ref": tags.get("ref"),
                "highway": tags.get("highway"),
                "maxspeed": tags.get("maxspeed"),
                "lanes": tags.get("lanes"),
                "bridge": tags.get("bridge"),
                "tunnel": tags.get("tunnel"),
                "curvatura_aprox": len(geom),
                "geometria": json.dumps({"type": "LineString", "coordinates": coords}),
            }
        )
    return vias, pontos_corredor


def _extrair_elementos(elements: list[dict]) -> pd.DataFrame:
    rows = []
    for el in elements:
        tags = el.get("tags", {})
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        tipo = "cruzamento"
        if tags.get("bridge") == "yes":
            tipo = "ponte"
        elif tags.get("tunnel") == "yes":
            tipo = "tunel"
        elif tags.get("highway") == "motorway_junction":
            tipo = "intersecao"

        rows.append(
            {
                "osm_id": el.get("id"),
                "tipo": tipo,
                "latitude": lat,
                "longitude": lon,
                "maxspeed": tags.get("maxspeed"),
                "lanes": tags.get("lanes"),
            }
        )
    return pd.DataFrame(rows)


def coletar_osm(logger: logging.Logger) -> tuple[Path, list[tuple[float, float]]]:
    DIR_SAIDA.mkdir(parents=True, exist_ok=True)

    try:
        data_vias = _query_overpass(_montar_query_br101())
        vias, pontos = _extrair_geometria(data_vias.get("elements", []))

        df_vias = pd.DataFrame(vias)
        saida_vias = DIR_SAIDA / "osm_br101_vias.parquet"
        df_vias.to_parquet(saida_vias, index=False)

        geojson_path = DIR_SAIDA / "br101_rj_corredor.geojson"
        features = []
        for _, row in df_vias.iterrows():
            features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "osm_id": row["osm_id"],
                        "ref": row["ref"],
                        "lanes": row["lanes"],
                        "maxspeed": row["maxspeed"],
                    },
                    "geometry": json.loads(row["geometria"]),
                }
            )
        geojson_path.write_text(
            json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False),
            encoding="utf-8",
        )

        data_elem = _query_overpass(_montar_query_elementos())
        df_elem = _extrair_elementos(data_elem.get("elements", []))
        saida_elem = DIR_SAIDA / "osm_br101_elementos.parquet"
        df_elem.to_parquet(saida_elem, index=False)

        registrar_qualidade(
            logger,
            "OpenStreetMap",
            "ok",
            len(df_vias) + len(df_elem),
            f"Vias: {len(df_vias)}, elementos: {len(df_elem)}",
            fonte_url="https://www.openstreetmap.org",
            api=OVERPASS_URL,
            crs="EPSG:4326 (WGS84)",
        )
        return saida_vias, pontos

    except Exception as exc:
        logger.error("OSM: %s", exc)
        registrar_qualidade(
            logger,
            "OpenStreetMap",
            "falha",
            0,
            str(exc),
        )
        raise
