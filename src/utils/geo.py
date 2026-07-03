"""Utilitários geoespaciais – WGS84 e distâncias."""

import math
from typing import Iterable

from pyproj import Geod

_GEOD = Geod(ellps="WGS84")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def ponto_proximo_corredor_km(
    lat: float,
    lon: float,
    pontos: Iterable[tuple[float, float]],
) -> float:
    """Distância mínima (km) de um ponto ao corredor definido por vértices."""
    pts = list(pontos)
    if not pts:
        return float("inf")
    min_dist = float("inf")
    for la, lo in pts:
        min_dist = min(min_dist, haversine_km(lat, lon, la, lo))
    return min_dist


def segmento_id(km_inicio: float, km_fim: float) -> str:
    return f"BR101_RJ_{int(km_inicio):03d}_{int(km_fim):03d}"


def km_para_segmento(km: float, tamanho: float = 5.0) -> tuple[float, float]:
    inicio = math.floor(km / tamanho) * tamanho
    fim = min(inicio + tamanho, 320.1)
    return inicio, fim


def gerar_segmentos(km_min: float, km_max: float, tamanho: float = 5.0) -> list[dict]:
    segmentos = []
    km = km_min
    while km < km_max:
        fim = min(km + tamanho, km_max)
        segmentos.append(
            {
                "trecho_id": segmento_id(km, fim),
                "br": 101,
                "km_inicio": km,
                "km_fim": fim,
                "latitude": None,
                "longitude": None,
            }
        )
        km = fim
    return segmentos
