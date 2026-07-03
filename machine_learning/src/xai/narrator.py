"""Geração de narrativas em linguagem natural a partir de explicações XAI."""

from machine_learning.src.config import TRADUCAO_FEATURES


def traduzir_feature(feature: str, valor: float) -> str:
    descricao = TRADUCAO_FEATURES.get(feature, feature.replace("_", " "))
    if valor > 0:
        return f"**{descricao}** (impacto +{valor:.1f})"
    return f"{descricao} (impacto {valor:.1f})"


def gerar_narrativa(trecho_id: str, shap_values: dict, predicao: dict) -> str:
    fatores_positivos = sorted(
        [(k, v) for k, v in shap_values.items() if v > 0],
        key=lambda x: -x[1],
    )[:4]

    partes = [traduzir_feature(f, v).replace("**", "") for f, v in fatores_positivos]
    classe = predicao["classe"]
    km = predicao["km_inicio"]
    score = predicao.get("score", 0)

    fatores_texto = "; ".join(partes) if partes else "dados históricos do corredor"

    return (
        f"O trecho {trecho_id} (km {km:.0f}) foi classificado como prioridade "
        f"**{classe}** (score {score:.1f}/100) devido a: {fatores_texto}."
    )
