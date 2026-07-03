"""Agente IA com LLM gratuito (Groq/Llama) + fallback local + base de conhecimento ML."""

import os
import re
from typing import Optional

import httpx

from machine_learning.src.agent.orchestrator import AgenteSSH

from .dashboard import compute_dashboard_kpis
from .data_loader import get_prepared_df, get_segments_year, segment_detail
from .ml_knowledge import eh_pergunta_conceitual, obter_conhecimento, responder_conceitos_local
from .simulator import simulate_investment

SYSTEM_PROMPT = """Você é o Especialista em Rodovias Inteligentes da plataforma Arteris Smart Sustainable Highways.

PAPEL:
- Explicar decisões de Machine Learning, dados e ESG para pessoas SEM formação técnica.
- Usar analogias do cotidiano (ex.: "como um médico que analisa sintomas antes de diagnosticar").
- Quando perguntarem sobre dados, modelos ou conceitos, eduque antes de dar números.

REGRAS:
1. Use os dados do CONTEXTO para números — nunca invente estatísticas.
2. Use a BASE DE CONHECIMENTO para explicar conceitos (ML, fontes, SHAP, features).
3. Português brasileiro, parágrafos curtos, bullet points quando útil.
4. Se a pergunta misturar conceito + trecho específico, explique o conceito E cite os dados.
5. Mencione limitações dos dados quando relevante (transparência).
6. Mencione ODS 3, 9, 11, 12, 13, 15 e 17 ao falar de ESG.
7. Evite: "como um modelo de linguagem", jargão sem explicação, respostas vagas.

ESTRUTURA IDEAL DE RESPOSTA:
- Uma frase direta respondendo a pergunta
- Explicação simples do conceito (se aplicável)
- Dados concretos do contexto (se aplicável)
- Conclusão prática (o que fazer com essa informação)"""


def _build_context(pergunta: str) -> str:
    kpis = compute_dashboard_kpis()
    df = get_prepared_df()
    latest = get_segments_year()
    top5 = latest.nlargest(5, "score_criticidade")

    trecho_id = _extract_trecho(pergunta)
    trecho_ctx = ""
    if trecho_id:
        row = latest[latest["trecho_id"] == trecho_id]
        if row.empty:
            hist = df[df["trecho_id"] == trecho_id]
            if not hist.empty:
                acc_total = int(hist["acidentes"].sum())
                mortos_total = int(hist["mortos"].sum())
                feridos = int(hist["feridos_graves"].sum())
                trecho_ctx = (
                    f"\nTrecho {trecho_id} (histórico 2010-2025): "
                    f"{acc_total} acidentes, {mortos_total} mortos, {feridos} feridos graves."
                )
        else:
            d = segment_detail(row.iloc[0])
            hist = df[df["trecho_id"] == trecho_id]
            trecho_ctx = f"""
Trecho selecionado: {d['km_label']} ({trecho_id})
Risco: {d['classe_label']} (score {d['score']}/100)
Acidentes no último ano: {d['acidentes_ano']}, mortos: {d['mortos_ano']}
Histórico total 2010-2025: {int(hist['acidentes'].sum())} acidentes, {int(hist['mortos'].sum())} mortos
Probabilidade acidente grave: {d['prob_acidente_grave_pct']}%
Índice degradação pavimento: {d['indice_degradacao']}/100
Motivos ML: {', '.join(d['motivos'])}
Sensores sugeridos: {', '.join(s['label'] for s in d['sensores']) or 'nenhum prioritário'}
Investimento: R$ {d['investimento_brl']:,} | ROI: {d['roi_meses']} meses
"""

    top_list = "\n".join(
        f"- km {int(r['km_inicio'])}-{int(r['km_fim']) if r['km_fim'] > r['km_inicio'] else int(r['km_inicio'])+5}: "
        f"{r['classe_criticidade']} (score {r['score_criticidade']:.0f}, "
        f"{int(r['acidentes'])} acidentes/ano, {int(r['mortos'])} mortos/ano)"
        for _, r in top5.iterrows()
    )

    sim_ctx = ""
    if any(w in pergunta.lower() for w in ["milh", "invest", "simul", "5 mil", "5mil"]):
        inv = 5_000_000
        m = re.search(r"r\$\s*([\d.,]+)\s*(milh|mi|m)?", pergunta.lower())
        if m:
            val = float(m.group(1).replace(".", "").replace(",", "."))
            if m.group(2) and "milh" in m.group(2):
                inv = val * 1_000_000
            elif m.group(2):
                inv = val * 1_000_000
            else:
                inv = val
        sim = simulate_investment(inv)
        sim_ctx = f"\nSimulação R$ {inv:,.0f}: {sim['mensagem_executiva']}"

    conhecimento = obter_conhecimento(pergunta)

    stats = f"""
Estatísticas gerais do corredor ({kpis['ano_referencia']}):
- Total acidentes no ano: {kpis['kpis']['total_acidentes_ano']}
- Total mortos no ano: {kpis['kpis']['total_mortos_ano']}
- Trechos críticos (Alta+Muito Alta): {kpis['kpis']['trechos_criticos']} de 65
- Sensores IoT recomendados: {kpis['kpis']['sensores_recomendados']}
- Índice ESG: {kpis['kpis']['indice_esg']}/100
"""

    blocos = [
        "CONTEXTO OPERACIONAL — BR-101/RJ (Arteris Fluminense)",
        stats,
        f"Top 5 trechos críticos:\n{top_list}",
        trecho_ctx,
        sim_ctx,
    ]
    if conhecimento:
        blocos.append(conhecimento)

    return "\n".join(b for b in blocos if b and str(b).strip())


def _extract_trecho(text: str) -> Optional[str]:
    return AgenteSSH()._extrair_trecho(text)


async def _call_groq(pergunta: str, context: str) -> str | None:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    async with httpx.AsyncClient(timeout=90) as client:
        r = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"{context}\n\nPERGUNTA DO USUÁRIO:\n{pergunta}"},
                ],
                "temperature": 0.35,
                "max_tokens": 1200,
            },
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def _call_xai_grok(pergunta: str, context: str) -> str | None:
    api_key = os.getenv("XAI_API_KEY")
    if not api_key:
        return None
    model = os.getenv("XAI_MODEL", "grok-2-latest")
    async with httpx.AsyncClient(timeout=90) as client:
        r = await client.post(
            "https://api.x.ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"{context}\n\nPERGUNTA:\n{pergunta}"},
                ],
                "temperature": 0.35,
                "max_tokens": 1200,
            },
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def _call_ollama(pergunta: str, context: str) -> str | None:
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "llama3.2")
    async with httpx.AsyncClient(timeout=120) as client:
        try:
            r = await client.post(
                f"{base}/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": f"{context}\n\nPERGUNTA:\n{pergunta}"},
                    ],
                    "stream": False,
                },
            )
            r.raise_for_status()
            return r.json()["message"]["content"]
        except Exception:
            return None


def _fallback(pergunta: str, context: str) -> str:
    # 1) Resposta educativa estruturada para conceitos
    conceito = responder_conceitos_local(pergunta)
    if conceito and eh_pergunta_conceitual(pergunta):
        # Se também há trecho na pergunta, enriquecer com dados operacionais
        trecho = _extract_trecho(pergunta)
        if trecho:
            agente = AgenteSSH()
            extra = agente.responder(pergunta)
            if "Informe o trecho" not in extra:
                return conceito + "\n\n---\n\n**Dados atuais deste trecho:**\n\n" + extra
        return conceito

    # 2) Pergunta operacional (trecho, investimento, ranking)
    agente = AgenteSSH()
    base = agente.responder(pergunta)

    # 3) Se pergunta genérica, oferecer menu educativo
    if "Informe o trecho" in base or len(base) < 120:
        if eh_pergunta_conceitual(pergunta):
            extra = responder_conceitos_local(pergunta)
            if extra:
                return extra
        return (
            base
            + "\n\n**Posso explicar em linguagem simples:**\n"
            "• De onde vêm os dados (PRF, INMET, DNIT, OSM, ANTT)\n"
            "• Como funcionam os 4 modelos de Machine Learning\n"
            "• O que é SHAP e por que confiar nas recomendações\n"
            "• O que significa VDM, criticidade, índice ESG\n"
            "• Limitações e qualidade dos dados"
        )

    trecho = _extract_trecho(pergunta)
    if trecho:
        df = get_prepared_df()
        hist = df[df["trecho_id"] == trecho]
        if not hist.empty:
            acc = int(hist["acidentes"].sum())
            mort = int(hist["mortos"].sum())
            prefix = (
                f"Entre 2010 e 2025, este segmento registrou **{acc} acidentes** "
                f"e **{mort} mortes** — dados oficiais da PRF.\n\n"
            )
            return prefix + base

    return base


async def chat(pergunta: str) -> dict:
    context = _build_context(pergunta)
    provider = "local"
    resposta = None

    for name, fn in [("groq", _call_groq), ("xai", _call_xai_grok), ("ollama", _call_ollama)]:
        try:
            resposta = await fn(pergunta, context)
            if resposta:
                provider = name
                break
        except Exception:
            continue

    if not resposta:
        resposta = _fallback(pergunta, context)
        provider = "local"

    return {"resposta": resposta, "provider": provider, "contexto_usado": bool(context)}
