"""Testes do agente conversacional."""

import pytest

from machine_learning.src.agent.orchestrator import AgenteSSH


@pytest.fixture
def agente():
    return AgenteSSH()


def test_extrair_trecho_km_com_prefixo(agente):
    assert agente._extrair_trecho("km 120-125") == "BR101_RJ_120_125"


def test_extrair_trecho_range_sem_km(agente):
    assert agente._extrair_trecho("120-125") == "BR101_RJ_120_125"


def test_extrair_trecho_solo_curto(agente):
    assert agente._extrair_trecho("120") == "BR101_RJ_120_125"


def test_detectar_intencao_do_contexto(agente):
    pergunta = (
        "Contexto da conversa recente:\n"
        "Usuário: Por que foi priorizado?\n"
        "Assistente: Informe o trecho (ex.: km 120-125) para explicar a priorização.\n\n"
        "Pergunta atual: km 120-125"
    )
    assert agente._detectar_intencao(pergunta.lower()) == "priorizacao"


def test_responder_trecho_sem_keyword_usa_priorizacao(agente):
    resposta = agente.responder("km 120-125")
    assert "Informe o trecho" not in resposta
    assert "BR101_RJ_120_125" in resposta or "120" in resposta
