"""Explainable AI — SHAP e LIME."""

from .explainer import explicar_trecho, gerar_narrativa
from .narrator import traduzir_feature

__all__ = ["explicar_trecho", "gerar_narrativa", "traduzir_feature"]
