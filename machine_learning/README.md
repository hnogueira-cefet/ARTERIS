# Smart Sustainable Highways — Arteris

**Arquitetura corporativa de Machine Learning + IoT + ESG para rodovias inteligentes**

| Atributo | Valor |
|----------|-------|
| Concessionária | Arteris — Autopista Fluminense |
| Corredor piloto | BR-101/RJ (km 0,0 – 320,1) |
| Período histórico | 2010 – 2025 |
| Fontes de dados | PRF, INMET, DNIT, OpenStreetMap, ANTT |
| Segmentação | 65 trechos de 5 km |

---

## Visão geral

O **Smart Sustainable Highways (SSH)** é uma plataforma de decisão que identifica automaticamente quais trechos rodoviários devem receber investimentos em infraestrutura e sensores IoT, maximizando segurança viária, sustentabilidade ambiental e eficiência operacional.

O sistema integra dados históricos oficiais com modelos preditivos, explicabilidade (XAI), um agente conversacional e um dashboard executivo ESG.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SMART SUSTAINABLE HIGHWAYS                           │
├──────────────┬──────────────┬──────────────┬──────────────┬───────────────┤
│  Data Lake   │ Feature Store│  PostGIS     │  DW Analítico│ Tempo Real    │
│  (Bronze/    │ (Feast)      │  (camadas    │ (Star Schema)│ (Kafka +      │
│   Silver/    │              │   vetoriais) │              │  Flink)       │
│   Gold)      │              │              │              │               │
├──────────────┴──────────────┴──────────────┴──────────────┴───────────────┤
│                     ENGENHARIA DE DADOS (Spark + Airflow)                   │
├─────────────────────────────────────────────────────────────────────────────┤
│  ML Models          │  XAI (SHAP/LIME)  │  Agente IA    │  Dashboard ESG  │
│  • Acidentes        │                   │  Conversacional│  (Power BI)    │
│  • Criticidade      │                   │               │                 │
│  • Pavimento        │                   │               │                 │
│  • Recomendação IoT │                   │               │                 │
├─────────────────────────────────────────────────────────────────────────────┤
│              MLOps (MLflow) │ DataOps │ AIOps │ Kubernetes + Docker        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Estrutura do projeto

```
machine_learning/
├── README.md                          # Este documento
├── requirements.txt                   # Dependências Python
├── configs/
│   ├── mlflow.yaml                    # Configuração MLflow
│   └── feature_store.yaml             # Definição de features
├── docs/
│   ├── 01-arquitetura-dados.md        # Data Lake, Feature Store, PostGIS, DW
│   ├── 02-engenharia-dados.md         # Ingestão, qualidade, versionamento
│   ├── 03-machine-learning.md         # Modelos preditivos e classificação
│   ├── 04-explainable-ai.md           # SHAP, LIME e narrativas
│   ├── 05-agente-conversacional.md    # Design do agente de IA
│   ├── 06-dashboard-esg.md            # Indicadores executivos
│   ├── 07-sustentabilidade-ods.md     # Alinhamento ODS 3, 9, 11, 12, 13
│   ├── 08-arquitetura-tecnologica.md  # Stack tecnológico completo
│   └── roadmap-implantacao.md         # Fases e cronograma
├── src/
│   ├── config.py                      # Configurações do projeto ML
│   ├── data/                          # Pipelines de ingestão e carga
│   ├── features/                      # Engenharia de features
│   ├── models/                        # Treinamento e inferência
│   ├── xai/                           # Explicabilidade SHAP/LIME
│   ├── agent/                         # Agente conversacional
│   └── api/                           # API REST de inferência
├── notebooks/                         # Jupyter notebooks exploratórios
├── infrastructure/
│   ├── docker/                        # Docker Compose local
│   └── kubernetes/                    # Manifests K8s
├── dashboards/powerbi/                # Especificação Power BI
└── tests/                             # Testes unitários
```

---

## Dataset de entrada

O projeto consome o dataset consolidado gerado pelo pipeline de coleta em `dados_brutos/`:

| Arquivo | Descrição |
|---------|-----------|
| `dados_brutos/processados/br101_rj_segmentos_5km.parquet` | 1.040 linhas (65 segmentos × 16 anos) |
| `dados_brutos/osm/br101_rj_corredor.geojson` | Geometria do corredor |

Schema principal: `trecho_id`, `km_inicio`, `km_fim`, `acidentes`, `mortos`, `feridos_graves`, `chuva_media`, `temperatura_media`, `vdm`, `tipo_pista`, `pontes`, `tuneis`, `geometria`, `ano`.

---

## Modelos de Machine Learning

| Modelo | Objetivo | Algoritmo | Saída |
|--------|----------|-----------|-------|
| **Predição de acidentes** | Quantidade e severidade | XGBoost Regressor + Poisson | `acidentes_previstos`, `mortos_previstos` |
| **Classificação de criticidade** | Priorização de trechos | CatBoost Classifier | Baixa / Média / Alta / Muito Alta |
| **Manutenção preditiva** | Degradação de pavimento | XGBoost Regressor | Índice de degradação (0–100) |
| **Recomendação IoT** | Sensores por trecho | CatBoost Multi-label | Radar, meteorológico, estrutural, câmera IA, vibração, ponte |

---

## Quick start

```bash
cd ARTERIS
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -r machine_learning/requirements.txt

# Treinar modelos com dados históricos
python -m machine_learning.src.models.train_all

# Gerar explicações XAI
python -m machine_learning.src.xai.explain --trecho BR101_RJ_120_125

# Subir stack local (MLflow + PostGIS + API)
cd machine_learning/infrastructure/docker
docker compose up -d
```

---

## Documentação detalhada

| Documento | Conteúdo |
|-----------|----------|
| [01 — Arquitetura de Dados](docs/01-arquitetura-dados.md) | Data Lake, Feature Store, PostGIS, DW, tempo real |
| [02 — Engenharia de Dados](docs/02-engenharia-dados.md) | Batch, streaming, qualidade, versionamento |
| [03 — Machine Learning](docs/03-machine-learning.md) | Modelos, features, métricas, validação |
| [04 — Explainable AI](docs/04-explainable-ai.md) | SHAP, LIME, narrativas automáticas |
| [05 — Agente Conversacional](docs/05-agente-conversacional.md) | RAG, prompts, casos de uso |
| [06 — Dashboard ESG](docs/06-dashboard-esg.md) | KPIs executivos e visualizações |
| [07 — Sustentabilidade ODS](docs/07-sustentabilidade-ods.md) | ODS 3, 9, 11, 12, 13 |
| [08 — Arquitetura Tecnológica](docs/08-arquitetura-tecnologica.md) | Stack completo e diagramas |
| [Roadmap de Implantação](docs/roadmap-implantacao.md) | Fases, marcos, equipe |

---

## Diagrama de arquitetura

```mermaid
flowchart TB
    subgraph FONTES["Fontes Externas"]
        PRF[PRF Acidentes]
        INMET[INMET Meteorologia]
        DNIT[DNIT Infraestrutura]
        OSM[OpenStreetMap]
        ANTT[ANTT Tráfego]
        IOT[Sensores IoT<br/>Tempo Real]
    end

    subgraph INGESTAO["Camada de Ingestão"]
        KAFKA[Apache Kafka]
        AIRFLOW[Apache Airflow]
        SPARK[Apache Spark]
    end

    subgraph ARMAZENAMENTO["Camada de Armazenamento"]
        LAKE[(Data Lake<br/>MinIO/S3)]
        POSTGIS[(PostgreSQL<br/>PostGIS)]
        FEAST[(Feature Store<br/>Feast)]
        DW[(Data Warehouse<br/>ClickHouse)]
    end

    subgraph ML["Camada de ML"]
        MLFLOW[MLflow]
        XGB[XGBoost]
        CAT[CatBoost]
        XAI[SHAP + LIME]
    end

    subgraph APLICACAO["Camada de Aplicação"]
        API[API REST<br/>FastAPI]
        AGENT[Agente<br/>Conversacional]
        PBI[Power BI<br/>Dashboard ESG]
        QGIS[QGIS<br/>Mapas]
    end

    PRF & INMET & DNIT & OSM & ANTT --> AIRFLOW
    IOT --> KAFKA
    AIRFLOW --> SPARK
    KAFKA --> SPARK
    SPARK --> LAKE
    SPARK --> POSTGIS
    LAKE --> FEAST
    POSTGIS --> FEAST
    FEAST --> XGB & CAT
    XGB & CAT --> MLFLOW
    MLFLOW --> XAI
    XAI --> API & AGENT
    DW --> PBI
    POSTGIS --> QGIS
    API --> PBI
```

---

## Fluxo de dados

```mermaid
flowchart LR
    A[Coleta Batch<br/>PRF/INMET/DNIT/OSM/ANTT] --> B[Bronze Layer<br/>Dados brutos]
    B --> C[Silver Layer<br/>Limpeza + DQ]
    C --> D[Gold Layer<br/>Features agregadas]
    D --> E[Feature Store]
    E --> F[Treino ML]
    F --> G[MLflow Registry]
    G --> H[Inferência]
    H --> I[XAI Narrativas]
    I --> J[Dashboard + Agente]

    K[IoT Streaming] --> L[Kafka Topics]
    L --> M[Flink/Spark Streaming]
    M --> N[Tempo Real DB]
    N --> E
```

---

## Alinhamento ESG e ODS

| ODS | Contribuição SSH |
|-----|------------------|
| **ODS 3** — Saúde e bem-estar | Redução de acidentes fatais via priorização inteligente |
| **ODS 9** — Indústria e inovação | Infraestrutura IoT e analytics preditivo |
| **ODS 11** — Cidades sustentáveis | Mobilidade segura e eficiente |
| **ODS 12** — Consumo responsável | Manutenção preditiva reduz desperdício de materiais |
| **ODS 13** — Ação climática | Redução de emissões por otimização de tráfego e manutenção |

---

## Licença e propriedade

Projeto interno Arteris — uso restrito à concessionária e parceiros autorizados.
