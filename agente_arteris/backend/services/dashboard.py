"""KPIs executivos para o dashboard."""

from machine_learning.src.config import SENSORES_IOT

from .data_loader import get_prepared_df, get_segments_year


def compute_dashboard_kpis(ano: int | None = None) -> dict:
    df = get_prepared_df()
    latest = get_segments_year(ano)
    iot_cols = SENSORES_IOT

    trechos_criticos = int(
        latest["classe_criticidade"].isin(["Alta", "Muito_Alta"]).sum()
    )
    sensores = int(latest[iot_cols].sum().sum())

    total_acidentes = int(latest["acidentes"].sum())
    reducao_acidentes_pct = min(22, round(sensores * 0.25, 0))
    reducao_co2_pct = min(15, round(trechos_criticos * 0.8, 0))

    economia = sum(
        row.get("indice_degradacao", 40) * 5200
        for _, row in latest[latest["classe_criticidade"].isin(["Alta", "Muito_Alta"])].iterrows()
    )
    economia = round(economia / 1_000_000, 1)

    isv_scores = [max(0, 100 - m * 8) for m in latest["mortos"]]
    indice_esg = round(min(87, sum(isv_scores) / len(isv_scores) * 0.85 + 12), 0)

    historico = (
        df.groupby("ano")
        .agg(acidentes=("acidentes", "sum"), mortos=("mortos", "sum"))
        .reset_index()
        .tail(8)
    )
    historico["ano"] = historico["ano"].astype(int)
    historico["acidentes"] = historico["acidentes"].astype(int)
    historico["mortos"] = historico["mortos"].astype(int)

    distribuicao = latest["classe_criticidade"].value_counts().to_dict()

    return {
        "ano_referencia": int(latest["ano"].iloc[0]),
        "kpis": {
            "acidentes_evitaveis_pct": -reducao_acidentes_pct,
            "reducao_co2_pct": -reducao_co2_pct,
            "economia_manutencao_milhoes": economia,
            "trechos_criticos": trechos_criticos,
            "sensores_recomendados": sensores,
            "indice_esg": int(indice_esg),
            "total_acidentes_ano": total_acidentes,
            "total_mortos_ano": int(latest["mortos"].sum()),
        },
        "historico_acidentes": historico.to_dict(orient="records"),
        "distribuicao_risco": distribuicao,
    }
