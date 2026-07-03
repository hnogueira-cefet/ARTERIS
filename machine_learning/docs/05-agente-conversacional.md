# 5. Agente Conversacional — Smart Sustainable Highways

## 5.1 Visão geral

O agente de IA do SSH é um assistente especializado em rodovias inteligentes, capaz de responder perguntas sobre priorização de trechos, investimentos recomendados, impactos esperados e retorno ESG — sempre fundamentado em dados e explicações XAI.

```mermaid
flowchart TB
    USER[Usuário] --> CHAT[Interface Chat<br/>Web / Teams / WhatsApp]
    CHAT --> ORCH[Orquestrador<br/>LangChain / LlamaIndex]
    ORCH --> RAG[RAG Engine]
    ORCH --> TOOLS[Ferramentas]
    
    RAG --> VDB[(Vector DB<br/>ChromaDB)]
    TOOLS --> API[API SSH]
    TOOLS --> XAI[Motor XAI]
    TOOLS --> GIS[PostGIS Queries]
    
    API --> ML[Modelos ML]
    XAI --> SHAP[SHAP/LIME]
    
    ORCH --> LLM[LLM<br/>GPT-4o / Llama 3]
    LLM --> CHAT
```

---

## 5.2 Casos de uso

### UC-01: Por que este trecho foi priorizado?

**Pergunta:** "Por que o trecho km 120-125 da BR-101 foi priorizado?"

**Fluxo:**
1. Agente identifica `trecho_id` = `BR101_RJ_120_125`
2. Chama `GET /api/v1/explain/BR101_RJ_120_125`
3. Recebe predição + SHAP + narrativa
4. LLM formata resposta executiva

**Resposta exemplo:**
> O trecho km 120-125 (BR-101/RJ, município de Campos dos Goytacazes) recebeu classificação **Muito Alta** (score 82,3/100) pelos seguintes motivos:
>
> 1. **18 mortes** registradas nos últimos 3 anos — 3× acima da média do corredor
> 2. **VDM de 12.400 veículos/dia** — tráfego intenso de cargas pesadas
> 3. **4 pontes** no segmento, incluindo estrutura com mais de 40 anos
> 4. **Chuva frequente** — 68% dos acidentes ocorrem com pista molhada
>
> Recomendação: instalação de radar inteligente, câmera com IA e monitor estrutural de pontes. Investimento estimado: R$ 485.000 com ROI em 3,2 anos.

---

### UC-02: Qual investimento deve ser realizado?

**Pergunta:** "Quais sensores devo instalar no km 200-205?"

**Fluxo:**
1. Identifica trecho e chama `GET /api/v1/recommend-iot/{trecho_id}`
2. Cruza com regras de negócio e orçamento disponível
3. Gera plano de investimento priorizado

**Resposta exemplo:**
> Para o trecho km 200-205, recomendo o seguinte pacote de sensores:
>
> | Sensor | Prioridade | Custo estimado | Justificativa |
> |--------|-----------|----------------|---------------|
> | Radar inteligente | Alta | R$ 180.000 | VDM 9.200; 40% acidentes por excesso de velocidade |
> | Estação meteorológica | Alta | R$ 45.000 | Chuva recorrente; alertas preventivos |
> | Câmera com IA | Média | R$ 120.000 | Detecção de incidentes em tempo real |
> | Monitor de ponte | Alta | R$ 95.000 | 2 pontes com idade > 35 anos |
>
> **Investimento total:** R$ 440.000 | **Prioridade geral:** Alta

---

### UC-03: Qual o impacto esperado?

**Pergunta:** "Qual a redução de acidentes esperada se implantarmos sensores no km 120-125?"

**Fluxo:**
1. Consulta modelo de acidentes (baseline vs. cenário com IoT)
2. Aplica fatores de eficácia por tipo de sensor
3. Calcula impacto quantificado

**Resposta exemplo:**
> Com a implantação do pacote IoT recomendado no km 120-125, estimamos:
>
> | Indicador | Atual | Projetado (12 meses) | Redução |
> |-----------|-------|---------------------|---------|
> | Acidentes/ano | 14 | 9 | **-36%** |
> | Mortes/ano | 3 | 1 | **-67%** |
> | Tempo resposta incidentes | 28 min | 8 min | **-71%** |
> | Multas por velocidade | — | +R$ 240K/ano | Receita adicional |
>
> *Estimativas baseadas em benchmarks de rodovias com perfil similar (ABCR, 2024).*

---

### UC-04: Qual o retorno ESG esperado?

**Pergunta:** "Qual o impacto ESG do investimento no km 120-125?"

**Fluxo:**
1. Calcula indicadores ESG com base no impacto projetado
2. Mapeia para ODS relevantes
3. Gera relatório ESG

**Resposta exemplo:**
> **Retorno ESG — Trecho km 120-125**
>
> | Indicador ESG | Valor | ODS |
> |---------------|-------|-----|
> | Vidas preservadas (estimativa 5 anos) | 8-12 | ODS 3 |
> | Redução CO₂ (otimização tráfego) | 420 ton/ano | ODS 13 |
> | Economia manutenção corretiva | R$ 1,2M em 5 anos | ODS 12 |
> | Índice de segurança viária | 45 → 72 (+60%) | ODS 11 |
> | Índice ESG rodoviário | 38 → 65 (+71%) | ODS 9 |
>
> O investimento está alinhado com a meta ESG da Arteris de reduzir acidentes fatais em 30% até 2030.

---

## 5.3 Arquitetura técnica do agente

### Componentes

| Componente | Tecnologia | Função |
|------------|-----------|--------|
| LLM | GPT-4o (Azure OpenAI) ou Llama 3 70B (on-premise) | Geração de respostas |
| Orquestrador | LangChain | Roteamento, memória, tools |
| RAG | LlamaIndex + ChromaDB | Contexto de documentação e relatórios |
| Tools | Python functions | Consulta API, PostGIS, MLflow |
| Memória | Redis (conversação) | Histórico de sessão |
| Guardrails | NeMo Guardrails / custom | Prevenção de alucinações |

### Ferramentas (Tools) disponíveis

```python
TOOLS = [
    {
        "name": "explicar_trecho",
        "description": "Explica por que um trecho foi priorizado",
        "parameters": {"trecho_id": "str"},
        "endpoint": "GET /api/v1/explain/{trecho_id}",
    },
    {
        "name": "recomendar_iot",
        "description": "Sugere sensores IoT para um trecho",
        "parameters": {"trecho_id": "str"},
        "endpoint": "GET /api/v1/recommend-iot/{trecho_id}",
    },
    {
        "name": "calcular_impacto",
        "description": "Estima redução de acidentes com IoT",
        "parameters": {"trecho_id": "str", "sensores": "list[str]"},
        "endpoint": "POST /api/v1/simulate-impact",
    },
    {
        "name": "consultar_esg",
        "description": "Retorna indicadores ESG de um trecho",
        "parameters": {"trecho_id": "str"},
        "endpoint": "GET /api/v1/esg/{trecho_id}",
    },
    {
        "name": "listar_top_trechos",
        "description": "Lista trechos mais críticos",
        "parameters": {"classe": "str", "limite": "int"},
        "endpoint": "GET /api/v1/segments?sort=criticidade&limit={limite}",
    },
    {
        "name": "consultar_acidentes",
        "description": "Busca histórico de acidentes por trecho/período",
        "parameters": {"trecho_id": "str", "ano_inicio": "int", "ano_fim": "int"},
        "endpoint": "GET /api/v1/accidents",
    },
]
```

---

## 5.4 RAG — Base de conhecimento

### Documentos indexados

| Documento | Fonte | Uso |
|-----------|-------|-----|
| Relatório de coleta BR-101/RJ | `dados_brutos/RELATORIO_COLETA.md` | Contexto de dados |
| Normas DNIT de pontes | PDF regulatório | Conformidade estrutural |
| Benchmarks ABCR | Relatórios setoriais | Estimativas de eficácia IoT |
| Política ESG Arteris | Documento interno | Metas e indicadores |
| Manuais de sensores | Fabricantes | Especificações técnicas |
| Histórico de explicações XAI | MLflow artifacts | Casos anteriores |

### Pipeline RAG

```mermaid
flowchart LR
    DOCS[Documentos] --> CHUNK[Chunking<br/>512 tokens]
    CHUNK --> EMB[Embeddings<br/>text-embedding-3-small]
    EMB --> VDB[(ChromaDB)]
    
    QUERY[Pergunta usuário] --> EMB2[Embedding query]
    EMB2 --> SEARCH[Similarity search<br/>top-k=5]
    VDB --> SEARCH
    SEARCH --> CTX[Contexto relevante]
    CTX --> LLM[LLM + prompt]
```

---

## 5.5 Prompt do sistema

```
Você é o assistente Smart Sustainable Highways da Arteris, especialista em 
rodovias inteligentes, segurança viária, IoT e ESG.

REGRAS:
1. Sempre baseie respostas em dados reais consultados via ferramentas (tools).
2. Nunca invente números — se não tiver dados, diga explicitamente.
3. Cite o trecho_id e km ao referenciar segmentos.
4. Inclua explicações XAI quando disponíveis.
5. Formate respostas com tabelas e indicadores quantificados.
6. Mencione ODS relevantes quando discutir ESG.
7. Responda em português brasileiro, tom profissional e acessível.
8. Para investimentos, sempre apresente custo estimado e ROI.

CONTEXTO:
- Corredor: BR-101/RJ, km 0-320,1 (Autopista Fluminense)
- Período de dados: 2010-2025
- 65 segmentos de 5 km
- Fontes: PRF, INMET, DNIT, OSM, ANTT
```

---

## 5.6 Guardrails e segurança

| Guardrail | Implementação |
|-----------|---------------|
| Anti-alucinação | Toda resposta numérica deve ter fonte (API ou RAG) |
| Escopo | Recusa perguntas fora do domínio rodoviário/ESG |
| Dados sensíveis | Não expõe dados pessoais de vítimas |
| Aprovação humana | Investimentos > R$ 1M requerem confirmação |
| Rate limiting | 60 req/min por usuário |
| Auditoria | Log completo de conversas com user_id e timestamp |

---

## 5.7 Canais de acesso

| Canal | Integração | Público-alvo |
|-------|-----------|--------------|
| Web (chat embutido) | React widget + WebSocket | Gestores, engenheiros |
| Microsoft Teams | Bot Framework | Equipe operacional |
| API REST | FastAPI `/api/v1/chat` | Integrações internas |
| Power BI Q&A | Custom visual | Executivos |

---

## 5.8 Métricas do agente

| Métrica | Target |
|---------|--------|
| Acurácia factual (human eval) | > 95% |
| Tempo de resposta | < 5 s |
| Satisfação do usuário (CSAT) | > 4.2/5 |
| Taxa de fallback (sem dados) | < 10% |
| Citações XAI por resposta | 100% quando aplicável |
