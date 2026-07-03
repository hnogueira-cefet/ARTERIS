#!/usr/bin/env python3
"""
Agente de Coleta de Dados – Rodovias Inteligentes
BR-101/RJ (Arteris Fluminense): Niterói ↔ divisa RJ/ES

Uso:
    python coletar_dados.py                    # coleta completa
    python coletar_dados.py --fontes prf osm   # fontes específicas
    python coletar_dados.py --anos 2020 2024   # intervalo de anos
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.collectors.antt_trafego import coletar_trafego
from src.collectors.dnit_infraestrutura import coletar_infraestrutura
from src.collectors.inmet_meteorologia import coletar_meteorologia
from src.collectors.osm_geometria import coletar_osm
from src.collectors.prf_acidentes import coletar_acidentes
from src.config import ANO_FIM, ANO_INICIO, DADOS_BRUTOS
from src.processing.consolidar import consolidar_dataset
from src.utils.logging_setup import salvar_qualidade, setup_logging

FONTES_DISPONIVEIS = ("prf", "inmet", "dnit", "osm", "antt", "consolidar")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Coleta de dados BR-101/RJ – Arteris Fluminense")
    p.add_argument(
        "--fontes",
        nargs="+",
        choices=FONTES_DISPONIVEIS,
        default=list(FONTES_DISPONIVEIS),
        help="Fontes a coletar (padrão: todas)",
    )
    p.add_argument("--ano-inicio", type=int, default=ANO_INICIO)
    p.add_argument("--ano-fim", type=int, default=ANO_FIM)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    DADOS_BRUTOS.mkdir(parents=True, exist_ok=True)

    logger, log_path = setup_logging()
    logger.info("=== Início da coleta BR-101/RJ | fontes=%s | anos=%d-%d ===", args.fontes, args.ano_inicio, args.ano_fim)

    corredor_pontos: list[tuple[float, float]] | None = None

    try:
        if "osm" in args.fontes:
            logger.info("--- OpenStreetMap ---")
            _, corredor_pontos = coletar_osm(logger)

        if "prf" in args.fontes:
            logger.info("--- PRF Acidentes ---")
            coletar_acidentes(logger, args.ano_inicio, args.ano_fim)

        if "inmet" in args.fontes:
            logger.info("--- INMET Meteorologia ---")
            coletar_meteorologia(logger, corredor_pontos, args.ano_inicio, args.ano_fim)

        if "dnit" in args.fontes:
            logger.info("--- DNIT Infraestrutura ---")
            coletar_infraestrutura(logger)

        if "antt" in args.fontes:
            logger.info("--- ANTT Tráfego ---")
            coletar_trafego(logger)

        if "consolidar" in args.fontes:
            logger.info("--- Consolidação ---")
            parquet = consolidar_dataset(logger)
            logger.info("Parquet final: %s", parquet)

    except Exception as exc:
        logger.exception("Coleta interrompida: %s", exc)
        salvar_qualidade(logger)
        return 1

    qualidade_path = salvar_qualidade(logger)
    logger.info("=== Coleta finalizada | log=%s | qualidade=%s ===", log_path, qualidade_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
