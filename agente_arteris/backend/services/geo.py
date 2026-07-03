"""GeoJSON para mapa inteligente."""

import json

from .data_loader import get_segments_year, parse_geometry, segment_detail


def build_geojson(ano: int | None = None) -> dict:
    segments = get_segments_year(ano)
    features = []

    for _, row in segments.iterrows():
        detail = segment_detail(row)

        # Usa centróide real — geometrias OSM do dataset estão duplicadas no mesmo ponto
        geometry = {
            "type": "Point",
            "coordinates": [detail["longitude"], detail["latitude"]],
        }

        features.append(
            {
                "type": "Feature",
                "properties": {
                    **detail,
                    "sensores_labels": [s["label"] for s in detail["sensores"]],
                },
                "geometry": geometry,
            }
        )

    return {"type": "FeatureCollection", "features": features}


def get_corredor_outline() -> dict | None:
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent.parent.parent / "dados_brutos" / "osm" / "br101_rj_corredor.geojson"
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)
