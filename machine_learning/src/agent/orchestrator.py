"""Orquestrador do agente conversacional Smart Sustainable Highways."""

import logging
import re
from typing import Optional

from machine_learning.src.config import CUSTO_SENSOR_BRL, FATOR_EFICACIA_IOT, SENSORES_IOT
from machine_learning.src.features.engineering import (
    carregar_dataset,
    criar_features,
    criar_target_criticidade,
    criar_target_iot,
    criar_target_pavimento,
)
from machine_learning.src.xai.explainer import explicar_trecho

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é o assistente Smart Sustainable Highways da Arteris.
Responda em português brasileiro, com dados concretos e tom profissional."""


class AgenteSSH:
    """Agente conversacional baseado em regras + dados reais (v1)."""

    def __init__(self):
        self._df = None

    def _garantir_dados(self):
        if self._df is None:
            df = carregar_dataset()
            df = criar_features(df)
            df = criar_target_criticidade(df)
            df = criar_target_pavimento(df)
            df = criar_target_iot(df)
            self._df = df

    def _extrair_trecho(self, pergunta: str) -> Optional[str]:
        match = re.search(r"BR101_RJ_\d{3}_\d{3}", pergunta, re.IGNORECASE)
        if match:
            return match.group(0).upper()

        km_match = re.search(
            r"km\s*(\d{1,3})(?:\s*[-–a]\s*(\d{1,3}))?",
            pergunta,
            re.IGNORECASE,
        )
        if km_match:
            km_ini = int(km_match.group(1))
            km_fim = int(km_match.group(2)) if km_match.group(2) else km_ini + 5
            return f"BR101_RJ_{km_ini:03d}_{km_fim:03d}"

        range_match = re.search(r"(?<![\d])(\d{1,3})\s*[-–]\s*(\d{1,3})(?![\d])", pergunta)
        if range_match:
            km_ini = int(range_match.group(1))
            km_fim = int(range_match.group(2))
            if 0 <= km_ini <= 500 and km_ini < km_fim <= 520:
                return f"BR101_RJ_{km_ini:03d}_{km_fim:03d}"

        trecho_match = re.search(r"trecho\s*(\d{1,3})", pergunta, re.IGNORECASE)
        if trecho_match:
            km_ini = int(trecho_match.group(1))
            return f"BR101_RJ_{km_ini:03d}_{km_ini + 5:03d}"

        if len(pergunta.strip()) <= 30:
            solo_match = re.search(r"(?<![\d])(\d{2,3})(?![\d])", pergunta)
            if solo_match:
                km_ini = int(solo_match.group(1))
                if 0 <= km_ini <= 500:
                    return f"BR101_RJ_{km_ini:03d}_{km_ini + 5:03d}"

        return None

    def _detectar_intencao(self, pergunta_lower: str) -> Optional[str]:
        priorizacao_kw = ["por que", "porque", "priorizado", "prioridade", "criticidade"]
        investimento_kw = ["investimento", "sensor", "instalar", "iot"]
        impacto_kw = ["impacto", "redução", "reducao", "acidentes"]
        esg_kw = ["esg", "ods", "sustentabilidade", "co2", "emiss"]
        ranking_kw = ["top", "críticos", "criticos", "ranking", "listar"]

        if any(k in pergunta_lower for k in priorizacao_kw):
            return "priorizacao"
        if any(k in pergunta_lower for k in investimento_kw):
            return "investimento"
        if any(k in pergunta_lower for k in impacto_kw):
            return "impacto"
        if any(k in pergunta_lower for k in esg_kw):
            return "esg"
        if any(k in pergunta_lower for k in ranking_kw):
            return "ranking"

        if "explicar a priorização" in pergunta_lower or "foi priorizado" in pergunta_lower:
            return "priorizacao"
        if "recomendar sensores" in pergunta_lower:
            return "investimento"
        if "estimar o impacto" in pergunta_lower:
            return "impacto"
        if "indicadores esg" in pergunta_lower or "retorno esg" in pergunta_lower:
            return "esg"

        if "informe o trecho" in pergunta_lower:
            if any(w in pergunta_lower for w in ["prioriz", "criticidade"]):
                return "priorizacao"
            if any(w in pergunta_lower for w in ["sensor", "iot"]):
                return "investimento"
            if "impacto" in pergunta_lower:
                return "impacto"
            if "esg" in pergunta_lower:
                return "esg"
            return "priorizacao"

        return None

    def responder(self, pergunta: str) -> str:
        pergunta_lower = pergunta.lower()
        trecho_id = self._extrair_trecho(pergunta)
        intencao = self._detectar_intencao(pergunta_lower)

        if intencao == "priorizacao":
            return self._responder_priorizacao(trecho_id, pergunta)
        if intencao == "investimento":
            return self._responder_investimento(trecho_id)
        if intencao == "impacto":
            return self._responder_impacto(trecho_id)
        if intencao == "esg":
            return self._responder_esg(trecho_id)
        if intencao == "ranking":
            return self._responder_ranking()

        if trecho_id:
            return self._responder_priorizacao(trecho_id, pergunta)

        return (
            "Sou o assistente Smart Sustainable Highways. Posso responder sobre:\n"
            "- Por que um trecho foi priorizado\n"
            "- Quais sensores IoT instalar\n"
            "- Impacto esperado de investimentos\n"
            "- Retorno ESG\n"
            "- Ranking de trechos críticos\n\n"
            "Informe o trecho (ex.: km 120-125 ou BR101_RJ_120_125)."
        )

    def _responder_priorizacao(self, trecho_id: Optional[str], pergunta: str) -> str:
        if not trecho_id:
            return "Informe o trecho (ex.: km 120-125) para explicar a priorização."
        try:
            explicacao = explicar_trecho(trecho_id)
            pred = explicacao["predicao"]
            return (
                f"**Priorização — {trecho_id}**\n\n"
                f"{explicacao['narrativa']}\n\n"
                f"- Acidentes (último ano): {pred['acidentes']}\n"
                f"- Mortos: {pred['mortos']}\n"
                f"- Índice de degradação: {pred['indice_degradacao']:.0f}/100\n"
                f"- Probabilidades: {', '.join(f'{k}: {v:.0%}' for k, v in pred['probabilidades'].items())}"
            )
        except FileNotFoundError:
            return self._responder_priorizacao_fallback(trecho_id)
        except Exception as e:
            logger.error("Erro ao explicar trecho: %s", e)
            return f"Erro ao consultar trecho {trecho_id}: {e}"

    def _responder_priorizacao_fallback(self, trecho_id: str) -> str:
        self._garantir_dados()
        row = self._df[self._df["trecho_id"] == trecho_id].sort_values("ano").tail(1)
        if row.empty:
            return f"Trecho {trecho_id} não encontrado."
        r = row.iloc[0]
        return (
            f"**Priorização — {trecho_id}** (km {r['km_inicio']:.0f}-{r['km_fim']:.0f})\n\n"
            f"Classificação: **{r['classe_criticidade']}** (score {r['score_criticidade']:.0f}/100)\n"
            f"- Acidentes: {int(r['acidentes'])}\n"
            f"- Mortos: {int(r['mortos'])}\n"
            f"- VDM: {r['vdm']:.0f}\n"
            f"- Pontes: {int(r['pontes'])}\n"
            f"- Chuva média: {r['chuva_media']:.2f} mm/h"
        )

    def _responder_investimento(self, trecho_id: Optional[str]) -> str:
        if not trecho_id:
            return "Informe o trecho para recomendar sensores IoT."
        self._garantir_dados()
        row = self._df[self._df["trecho_id"] == trecho_id].sort_values("ano").tail(1)
        if row.empty:
            return f"Trecho {trecho_id} não encontrado."
        r = row.iloc[0]

        linhas = [f"**Recomendação IoT — {trecho_id}** (km {r['km_inicio']:.0f}-{r['km_fim']:.0f})\n"]
        custo_total = 0
        for sensor in SENSORES_IOT:
            if r.get(sensor, 0) == 1:
                custo = CUSTO_SENSOR_BRL[sensor]
                custo_total += custo
                nome = sensor.replace("_", " ").title()
                linhas.append(f"- {nome}: R$ {custo:,.0f}")

        if custo_total == 0:
            linhas.append("Nenhum sensor prioritário identificado para este trecho no momento.")
        else:
            linhas.append(f"\n**Investimento total estimado:** R$ {custo_total:,.0f}")

        return "\n".join(linhas)

    def _responder_impacto(self, trecho_id: Optional[str]) -> str:
        if not trecho_id:
            return "Informe o trecho para estimar o impacto."
        self._garantir_dados()
        row = self._df[self._df["trecho_id"] == trecho_id].sort_values("ano").tail(1)
        if row.empty:
            return f"Trecho {trecho_id} não encontrado."
        r = row.iloc[0]

        reducao = 0.0
        for sensor in SENSORES_IOT:
            if r.get(sensor, 0) == 1:
                reducao += FATOR_EFICACIA_IOT[sensor]
        reducao = min(reducao * 1.2, 0.50)

        acidentes_atual = int(r["acidentes"])
        acidentes_proj = max(1, int(acidentes_atual * (1 - reducao)))
        mortos_atual = int(r["mortos"])
        mortos_proj = max(0, int(mortos_atual * (1 - reducao * 1.5)))

        return (
            f"**Impacto estimado — {trecho_id}** (12 meses com IoT)\n\n"
            f"| Indicador | Atual | Projetado | Redução |\n"
            f"|-----------|-------|-----------|--------|\n"
            f"| Acidentes/ano | {acidentes_atual} | {acidentes_proj} | -{reducao:.0%} |\n"
            f"| Mortes/ano | {mortos_atual} | {mortos_proj} | -{min(reducao*1.5, 0.67):.0%} |\n\n"
            f"*Estimativas baseadas em benchmarks setoriais (ABCR).*"
        )

    def _responder_esg(self, trecho_id: Optional[str]) -> str:
        if not trecho_id:
            return "Informe o trecho para consultar indicadores ESG."
        self._garantir_dados()
        row = self._df[self._df["trecho_id"] == trecho_id].sort_values("ano").tail(1)
        if row.empty:
            return f"Trecho {trecho_id} não encontrado."
        r = row.iloc[0]

        vdm = r["vdm"] if r["vdm"] > 0 else 5000
        co2_evitado = vdm * 5 * 365 * 0.12 * 0.08 / 1000
        isv = max(0, 100 - r["mortos"] * 10)
        ier = 0.30 * (isv / 100) + 0.20 * 0.15 + 0.20 * 0.25 + 0.15 * 0.40 + 0.15 * 0.80

        return (
            f"**Retorno ESG — {trecho_id}**\n\n"
            f"| Indicador ESG | Valor | ODS |\n"
            f"|---------------|-------|-----|\n"
            f"| CO₂ evitado estimado | {co2_evitado:.0f} ton/ano | ODS 13 |\n"
            f"| Índice de segurança viária | {isv:.0f}/100 | ODS 3, 11 |\n"
            f"| Índice ESG rodoviário | {ier*100:.0f}/100 | ODS 9 |\n"
            f"| Economia manutenção (5 anos) | R$ {r['indice_degradacao']*5000:,.0f} | ODS 12 |\n\n"
            f"Alinhado com metas ESG Arteris 2030."
        )

    def _responder_ranking(self) -> str:
        self._garantir_dados()
        ultimo_ano = self._df["ano"].max()
        ranking = (
            self._df[self._df["ano"] == ultimo_ano]
            .nlargest(10, "score_criticidade")[["trecho_id", "km_inicio", "km_fim", "score_criticidade", "classe_criticidade", "acidentes", "mortos"]]
        )

        linhas = [f"**Top 10 trechos prioritários — {ultimo_ano}**\n"]
        for i, (_, r) in enumerate(ranking.iterrows(), 1):
            linhas.append(
                f"{i}. {r['trecho_id']} (km {r['km_inicio']:.0f}-{r['km_fim']:.0f}) — "
                f"**{r['classe_criticidade']}** (score {r['score_criticidade']:.0f}) — "
                f"{int(r['acidentes'])} acidentes, {int(r['mortos'])} mortos"
            )
        return "\n".join(linhas)
