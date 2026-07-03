"""Base de conhecimento ML/ESG para o Agente Especialista — linguagem acessível."""

# Glossário e conceitos explicados para leigos
KNOWLEDGE = {
    "visao_geral": """
O Smart Sustainable Highways (SSH) é um sistema de inteligência para a BR-101/RJ (Arteris Fluminense)
que analisa 16 anos de dados (2010–2025), divide a rodovia em 65 trechos de 5 km e usa Machine Learning
para responder: onde investir em sensores IoT, quais trechos são mais perigosos e qual o impacto ESG esperado.
""",
    "fontes_dados": """
FONTES DE DADOS (todas oficiais e abertas):

1. PRF — Polícia Rodoviária Federal
   O que é: registros de acidentes com mortos, feridos, causa, km e condições do tempo.
   Período: 2010–2025 | ~28.145 acidentes no trecho.
   Uso no ML: prever quantidade de acidentes e identificar trechos perigosos.

2. INMET — Instituto Nacional de Meteorologia
   O que é: chuva, temperatura e umidade de 12 estações próximas ao corredor.
   Uso no ML: entender se acidentes aumentam com chuva ou calor.

3. DNIT — Departamento Nacional de Infraestrutura de Transportes
   O que é: tipo de pista (duplicada/simples), extensão e administração da via (SNV).
   Uso no ML: diferenciar trechos com pista simples (mais risco) de duplicada.

4. OpenStreetMap (OSM)
   O que é: mapa colaborativo com pontes, túneis, geometria da rodovia.
   Uso no ML: contar pontes e estruturas que exigem sensores especiais.

5. ANTT — Agência Nacional de Transportes Terrestres
   O que é: volume de tráfego (VDM) e velocidade medidos por radares/SAT da concessionária.
   Período principal: 2022–2025 | 16 equipamentos de contagem.
   Uso no ML: trechos com muito tráfego tendem a ter mais acidentes.

DATASET FINAL: 1.040 linhas (65 trechos × 16 anos), arquivo Parquet consolidado.
""",
    "segmentacao": """
SEGMENTAÇÃO DA RODOVIA:
- Rodovia: BR-101/RJ, km 0 (divisa RJ/ES) até km 320 (Niterói).
- Cada trecho tem 5 km (ex.: km 120–125 = BR101_RJ_120_125).
- Total: 65 segmentos.
- Por quê 5 km? Equilíbrio entre precisão geográfica e dados suficientes para o modelo aprender padrões.
""",
    "modelo_acidentes": """
MODELO 1 — PREDIÇÃO DE ACIDENTES
- O que faz: estima quantos acidentes e quão graves serão em cada trecho no próximo ano.
- Algoritmo: XGBoost (árvores de decisão combinadas — como vários especialistas votando juntos).
- Entrada: histórico de acidentes, chuva, tráfego (VDM), pontes, tipo de pista.
- Saída: número previsto de acidentes e índice de severidade (mortos + feridos graves).
- Em linguagem simples: "Se nada mudar, este trecho terá cerca de X acidentes no próximo ano."
""",
    "modelo_criticidade": """
MODELO 2 — CLASSIFICAÇÃO DE CRITICIDADE
- O que faz: classifica cada trecho em 4 níveis de prioridade para investimento.
- Algoritmo: CatBoost (similar ao XGBoost, bom com categorias como tipo de pista).
- Classes:
  · Baixa (verde) — monitoramento passivo
  · Média (amarelo) — sensores básicos
  · Alta (laranja) — radares e câmeras
  · Muito Alta (vermelho) — pacote completo de IoT + intervenção urgente
- Score de 0 a 100 combina: acidentes, mortos, tráfego, pontes e chuva.
""",
    "modelo_pavimento": """
MODELO 3 — MANUTENÇÃO PREDITIVA DE PAVIMENTO
- O que faz: estima o índice de degradação do asfalto (0–100) e quando será necessária manutenção.
- Algoritmo: XGBoost Regressor.
- Fatores: volume de tráfego, chuva, idade estimada, acidentes (pista ruim causa acidentes).
- Em linguagem simples: "Este trecho precisará de recapeamento nos próximos X meses se nada for feito."
- Nota: na fase atual usa índice proxy; com sensores de vibração IoT, o modelo ficará mais preciso.
""",
    "modelo_iot": """
MODELO 4 — RECOMENDAÇÃO DE SENSORES IoT
- O que faz: sugere quais sensores instalar em cada trecho prioritário.
- Algoritmo: CatBoost multi-label (6 decisões sim/não por trecho).
- Sensores possíveis:
  · Radar inteligente — excesso de velocidade e fluxo
  · Estação meteorológica — alertas de chuva em tempo real
  · Sensor estrutural — monitorar pontes
  · Câmera com IA — detectar incidentes automaticamente
  · Sensor de vibração — degradação do pavimento
  · Monitor de ponte — conformidade e segurança estrutural
""",
    "xai": """
EXPLICABILIDADE (XAI) — Por que o modelo decidiu assim?

SHAP: mostra quanto cada fator contribuiu para a decisão (como uma "nota" por variável).
  Exemplo: "Mortos no ano anterior +18 pontos; chuva +8 pontos."

LIME: gera explicação local em linguagem natural para um trecho específico.

Narrativa automática: o sistema traduz números técnicos para frases como:
  "Este trecho foi priorizado devido ao alto número de acidentes fatais, elevado VDM,
   presença de pontes e incidência recorrente de chuva."

Por que isso importa? Gestores e auditores (ANTT/DNIT) precisam confiar e verificar as decisões — não é caixa-preta.
""",
    "features": """
PRINCIPAIS VARIÁVEIS (FEATURES) QUE O MODELO USA:

| Variável | O que significa para leigos |
|----------|----------------------------|
| acidentes | Quantos acidentes ocorreram no trecho naquele ano |
| mortos | Número de mortes — indicador mais grave |
| feridos_graves | Pessoas com lesões sérias |
| vdm | Volume Diário Médio — quantos carros passam por dia |
| chuva_media | Quanto choveu na região (mm/h médio) |
| temperatura_media | Calor ou frio no período |
| qtd_pontes / qtd_túneis | Estruturas que aumentam complexidade e risco |
| tipo_pista | Duplicada ou simples — pista simples é mais perigosa |
| acidentes_lag1 | Acidentes do ano anterior (o passado ajuda a prever o futuro) |
| acidentes_media_3a | Média dos últimos 3 anos — tendência |
| taxa_mortalidade | Proporção de mortes por acidente |
| indice_degradacao | Quão desgastado está o pavimento (0–100) |
""",
    "limitacoes": """
LIMITAÇÕES DOS DADOS (transparência importante):

1. Coordenadas de acidentes (PRF): ~72% sem GPS exato — usamos média por trecho.
2. Meteorologia: média regional, não km a km.
3. Tráfego (VDM): só onde há equipamento ANTT — muitos trechos usam estimativa.
4. Pavimento: índice proxy até sensores IoT reais serem instalados.
5. Queda de acidentes após 2015: mudança no sistema da PRF, não necessariamente menos acidentes reais.

O agente deve mencionar essas limitações quando perguntarem sobre confiabilidade dos dados.
""",
    "esg": """
ESG E ODS — Sustentabilidade:

- ODS 3 (Saúde): reduzir mortes no trânsito priorizando trechos críticos.
- ODS 9 (Inovação): sensores IoT e analytics preditivo na infraestrutura.
- ODS 11 (Cidades): mobilidade mais segura ao longo do corredor.
- ODS 12 (Consumo): manutenção preventiva evita desperdício de asfalto.
- ODS 13 (Clima): menos congestionamento = menos CO₂.
- ODS 15 (Vida terrestre): gestão ambiental e redução de impactos na fauna e flora ao longo do corredor.
- ODS 17 (Parcerias): integração de dados públicos e ecossistema concessionária + órgãos + tecnologia.

Índice ESG rodoviário: nota 0–100 que combina segurança, sustentabilidade, economia e inovação.
""",
    "ml_ops": """
COMO O SISTEMA APRENDE (MLOps simplificado):

1. Coleta — scripts baixam dados das 5 fontes automaticamente.
2. Tratamento — limpeza, preenchimento de lacunas, junção por trecho de 5 km.
3. Treino — modelos aprendem com 2010–2020, validam em 2021–2022, testam em 2023–2025.
4. Explicação — SHAP gera justificativa para cada predição.
5. Deploy — API e plataforma web consomem os modelos em tempo real.
6. Retreino — periodicamente com dados novos (mensal/anual).
""",
}

# Palavras-chave → seções do conhecimento
TOPIC_KEYWORDS: dict[str, list[str]] = {
    "fontes_dados": [
        "dado", "fonte", "prf", "inmet", "dnit", "osm", "antt", "origem", "coleta",
        "de onde", "dataset", "parquet", "histórico",
    ],
    "segmentacao": ["segmento", "trecho", "5 km", "5km", "divisão", "dividir", "65"],
    "modelo_acidentes": ["acidente", "previsão", "predição", "prever", "severidade", "xgboost"],
    "modelo_criticidade": [
        "criticidade", "prioridade", "classificação", "classe", "risco", "catboost",
        "baixa", "média", "alta", "crítico", "score",
    ],
    "modelo_pavimento": ["pavimento", "degradação", "manutenção", "asfalto", "iri", "recapeamento"],
    "modelo_iot": ["iot", "sensor", "radar", "câmera", "meteorológ", "monitor", "implantar"],
    "xai": [
        "shap", "lime", "explic", "xai", "por que o modelo", "caixa-preta", "justific",
        "narrativa", "confiança", "audit",
    ],
    "features": [
        "feature", "variável", "vdm", "tráfego", "variavel", "entrada do modelo",
        "o que o modelo usa", "taxa_mortalidade",
    ],
    "limitacoes": ["limitação", "confiável", "confiabilidade", "erro", "faltante", "qualidade", "lacuna"],
    "esg": ["esg", "ods", "sustentab", "co2", "emiss", "clima", "ambiental"],
    "ml_ops": [
        "mlops", "treino", "treinar", "como funciona", "pipeline", "aprende",
        "machine learning", "modelo", "algoritmo", "inteligência artificial", "ia",
    ],
    "visao_geral": ["o que é", "como é", "projeto", "plataforma", "ssh", "smart sustainable"],
}


def detectar_topicos(pergunta: str) -> list[str]:
    p = pergunta.lower()
    scores: dict[str, int] = {}
    for topico, keywords in TOPIC_KEYWORDS.items():
        scores[topico] = sum(1 for kw in keywords if kw in p)
    ordenados = sorted(scores.items(), key=lambda x: -x[1])
    ativos = [t for t, s in ordenados if s > 0]
    if not ativos:
        # Pergunta genérica sobre dados/ML
        if any(w in p for w in ["dado", "ml", "modelo", "como", "o que", "explica", "entender"]):
            return ["visao_geral", "fontes_dados", "modelo_criticidade", "xai"]
        return []
    return ativos[:4]  # máximo 4 seções para não estourar contexto


def obter_conhecimento(pergunta: str) -> str:
    topicos = detectar_topicos(pergunta)
    if not topicos:
        return ""
    partes = ["=== BASE DE CONHECIMENTO (explique em linguagem simples) ==="]
    for t in topicos:
        partes.append(KNOWLEDGE[t].strip())
    partes.append(
        "\nINSTRUÇÃO: Use analogias do dia a dia. Evite jargão sem explicar. "
        "Se citar um modelo, diga o que ele faz antes do nome técnico."
    )
    return "\n\n".join(partes)


def eh_pergunta_conceitual(pergunta: str) -> bool:
    p = pergunta.lower()
    gatilhos = [
        "o que é", "o que e", "como funciona", "explique", "explica",
        "entenda", "conceito", "machine learning", "modelo", "algoritmo",
        "dados", "fonte", "shap", "lime", "feature", "variável", "variavel",
        "vdm", "esg", "ods", "iot", "xgboost", "catboost", "mlops",
        "de onde vem", "como o sistema", "como vocês", "como voces",
        "o que significa", "qual a diferença", "por que usam",
    ]
    return any(g in p for g in gatilhos) or bool(detectar_topicos(pergunta))


def responder_conceitos_local(pergunta: str) -> str | None:
    """Respostas estruturadas sem LLM para perguntas conceituais frequentes."""
    p = pergunta.lower()

    if any(w in p for w in ["fonte", "de onde", "dados", "prf", "inmet", "coleta"]):
        return (
            "**De onde vêm os dados?**\n\n"
            "Usamos 5 fontes oficiais brasileiras, todas públicas:\n\n"
            "• **PRF** — histórico de acidentes (28 mil registros, 2010–2025)\n"
            "• **INMET** — clima (chuva e temperatura)\n"
            "• **DNIT** — tipo de pista e infraestrutura\n"
            "• **OpenStreetMap** — pontes, túneis e mapa\n"
            "• **ANTT** — volume de tráfego (quantos carros passam por dia)\n\n"
            "Tudo é consolidado em trechos de **5 km** ao longo da BR-101/RJ — "
            "são **65 trechos** analisados por **16 anos**. "
            "Pense nisso como unir o boletim de ocorrência, o tempo, o mapa e o contador de carros "
            "em uma única planilha inteligente."
        )

    if any(w in p for w in ["machine learning", "modelo", "algoritmo", "como funciona", "como aprende"]):
        return (
            "**Como o Machine Learning funciona aqui?**\n\n"
            "Imagine que você analisa 16 anos de acidentes manualmente — seria impossível ver todos os padrões. "
            "O computador faz isso com **4 modelos especializados**:\n\n"
            "1. **Predição de acidentes** — quantos acidentes esperar no próximo ano\n"
            "2. **Criticidade** — classifica o trecho em Baixa, Média, Alta ou Crítica\n"
            "3. **Pavimento** — prevê quando o asfalto precisará de manutenção\n"
            "4. **IoT** — sugere quais sensores instalar (radar, câmera, etc.)\n\n"
            "Os algoritmos **XGBoost** e **CatBoost** funcionam como centenas de perguntas sim/não "
            "em árvore de decisão — \"tem muita chuva?\", \"teve mortes?\", \"muito tráfego?\" — "
            "e no final calculam um score de risco."
        )

    if any(w in p for w in ["shap", "lime", "explic", "xai", "por que o modelo", "caixa"]):
        return (
            "**Como explicamos as decisões do modelo? (XAI)**\n\n"
            "Muita gente desconfia de IA porque parece uma \"caixa-preta\". "
            "Por isso usamos **SHAP** e **LIME**:\n\n"
            "• **SHAP** — mostra o peso de cada fator (ex.: mortos +18, chuva +8)\n"
            "• **Narrativa automática** — traduz isso para português claro\n\n"
            "Exemplo real: *\"Este trecho foi priorizado devido ao alto número de mortos, "
            "elevado tráfego e presença de pontes.\"*\n\n"
            "Assim, gestores e auditores podem verificar e confiar na recomendação."
        )

    if any(w in p for w in ["vdm", "tráfego", "trafego", "volume"]):
        return (
            "**O que é VDM?**\n\n"
            "**VDM** significa *Volume Diário Médio* — é a quantidade média de veículos "
            "que passam por um ponto da rodovia em um dia.\n\n"
            "Quanto maior o VDM, maior o desgaste do pavimento e, em geral, "
            "maior a chance de acidentes. Os dados vêm dos equipamentos de contagem da ANTT "
            "(radares e sensores SAT da Autopista Fluminense)."
        )

    if any(w in p for w in ["esg", "ods", "sustentab"]):
        return KNOWLEDGE["esg"].strip() + (
            "\n\nEm resumo: cada real investido em trecho crítico pode salvar vidas, "
            "reduzir emissões e evitar manutenção emergencial mais cara."
        )

    if any(w in p for w in ["limitação", "confiável", "qualidade", "erro"]):
        return (
            "**Limitações e transparência dos dados**\n\n"
            + KNOWLEDGE["limitacoes"].strip()
        )

    topicos = detectar_topicos(pergunta)
    if topicos:
        return "\n\n".join(KNOWLEDGE[t].strip() for t in topicos[:2])

    return None
