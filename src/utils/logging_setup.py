"""Configuração de logs estruturados para a coleta."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import LOG_DIR


def setup_logging(nome_execucao: str | None = None) -> tuple[logging.Logger, Path]:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    nome = nome_execucao or f"coleta_{ts}"
    log_path = LOG_DIR / f"{nome}.log"
    qualidade_path = LOG_DIR / f"{nome}_qualidade.json"

    logger = logging.getLogger("arteris_coleta")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)

    logger._qualidade_path = qualidade_path  # type: ignore[attr-defined]
    logger._qualidade: list[dict[str, Any]] = []  # type: ignore[attr-defined]
    return logger, log_path


def registrar_qualidade(
    logger: logging.Logger,
    fonte: str,
    status: str,
    registros: int = 0,
    observacoes: str = "",
    **extra: Any,
) -> None:
    entrada = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "fonte": fonte,
        "status": status,
        "registros": registros,
        "observacoes": observacoes,
        **extra,
    }
    logger._qualidade.append(entrada)  # type: ignore[attr-defined]
    logger.info(
        "Qualidade | fonte=%s | status=%s | registros=%d | %s",
        fonte,
        status,
        registros,
        observacoes,
    )


def salvar_qualidade(logger: logging.Logger) -> Path:
    path: Path = logger._qualidade_path  # type: ignore[attr-defined]
    with path.open("w", encoding="utf-8") as f:
        json.dump(logger._qualidade, f, ensure_ascii=False, indent=2)  # type: ignore[attr-defined]
    return path
