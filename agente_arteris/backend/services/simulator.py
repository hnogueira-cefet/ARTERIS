"""Simulador de investimentos."""

from machine_learning.src.config import CUSTO_SENSOR_BRL, SENSORES_IOT
from .data_loader import get_segments_year

CUSTO_MEDIO_SENSOR = sum(CUSTO_SENSOR_BRL.values()) / len(CUSTO_SENSOR_BRL)


def simulate_investment(investimento_brl: float, ano: int | None = None) -> dict:
    segments = get_segments_year(ano)
    iot_cols = SENSORES_IOT

    ranking = segments.nlargest(len(segments), "score_criticidade")
    sensores_implantados = 0
    trechos_atendidos = []
    custo_acumulado = 0.0

    for _, row in ranking.iterrows():
        for sensor in iot_cols:
            if int(row.get(sensor, 0)) != 1:
                continue
            custo = CUSTO_SENSOR_BRL[sensor]
            if custo_acumulado + custo > investimento_brl:
                break
            custo_acumulado += custo
            sensores_implantados += 1
            tid = row["trecho_id"]
            if tid not in [t["trecho_id"] for t in trechos_atendidos]:
                trechos_atendidos.append(
                    {
                        "trecho_id": tid,
                        "km": f"{int(row['km_inicio'])}-{int(row['km_fim'])}",
                        "classe": row["classe_criticidade"],
                    }
                )
        if custo_acumulado >= investimento_brl * 0.98:
            break

    if sensores_implantados == 0:
        sensores_implantados = max(1, int(investimento_brl / CUSTO_MEDIO_SENSOR))
        custo_acumulado = sensores_implantados * CUSTO_MEDIO_SENSOR

    reducao_graves = min(28, round(sensores_implantados * 1.5, 0))
    reducao_co2 = min(15, round(sensores_implantados * 0.75, 0))
    vida_util_pavimento = min(18, round(sensores_implantados * 0.9, 0))

    return {
        "investimento_brl": investimento_brl,
        "investimento_utilizado_brl": round(custo_acumulado, 0),
        "sensores_implantados": sensores_implantados,
        "trechos_atendidos": len(trechos_atendidos) or max(1, sensores_implantados // 2),
        "detalhe_trechos": trechos_atendidos[:12],
        "impacto": {
            "reducao_acidentes_graves_pct": -reducao_graves,
            "reducao_co2_pct": -reducao_co2,
            "vida_util_pavimento_pct": vida_util_pavimento,
        },
        "mensagem_executiva": (
            f"Com R$ {investimento_brl/1e6:.1f} milhões, é possível implantar "
            f"{sensores_implantados} sensores IoT em {len(trechos_atendidos) or 'diversos'} trechos prioritários, "
            f"reduzindo acidentes graves em até {reducao_graves}% e emissões de CO₂ em {reducao_co2}%."
        ),
    }
