# 1. Arquitetura de Dados — Smart Sustainable Highways

## 1.1 Visão geral

A arquitetura de dados do SSH segue o padrão **Medallion Architecture** (Bronze → Silver → Gold) com camadas especializadas para geoespacial, features de ML e analytics em tempo real.

```mermaid
flowchart TB
    subgraph BRONZE["Bronze — Dados Brutos"]
        B1[PRF ZIPs anuais]
        B2[INMET ZIPs horários]
        B3[DNIT SNV XLS]
        B4[OSM GeoJSON/Parquet]
        B5[ANTT CSVs]
        B6[IoT JSON/Avro]
    end

    subgraph SILVER["Silver — Dados Tratados"]
        S1[Acidentes normalizados]
        S2[Meteorologia por estação]
        S3[Infraestrutura SNV]
        S4[Geometria segmentada]
        S5[Tráfego por km]
        S6[Telemetria IoT]
    end

    subgraph GOLD["Gold — Dados Analíticos"]
        G1[Segmentos 5km agregados]
        G2[Features ML]
        G3[KPIs ESG]
        G4[Scores de criticidade]
    end

    BRONZE --> SILVER --> GOLD
```

---

## 1.2 Data Lake

### Propósito
Repositório central de dados brutos e processados, com versionamento temporal e particionamento por fonte, ano e segmento.

### Tecnologia
- **Produção:** Amazon S3 ou MinIO (on-premise)
- **Formato:** Apache Parquet (columnar, compressão Snappy)
- **Catálogo:** Apache Iceberg ou Delta Lake para ACID e time-travel

### Estrutura de diretórios

```
s3://arteris-ssh-data-lake/
├── bronze/
│   ├── prf/acidentes/ano=YYYY/
│   ├── inmet/meteorologia/ano=YYYY/
│   ├── dnit/snv/versao=202407a/
│   ├── osm/corredor/br=101/uf=RJ/
│   ├── antt/trafego/ano=YYYY/
│   └── iot/telemetria/data=YYYY-MM-DD/
├── silver/
│   ├── acidentes_segmentados/
│   ├── meteorologia_segmentada/
│   ├── infraestrutura_segmentada/
│   ├── trafego_segmentado/
│   └── iot_agregado/
└── gold/
    ├── segmentos_5km/
    ├── features_ml/
    ├── scores_criticidade/
    └── kpis_esg/
```

### Particionamento

| Camada | Chaves de partição | Retenção |
|--------|-------------------|----------|
| Bronze | `fonte`, `ano`, `data_ingestao` | 10 anos (compliance) |
| Silver | `trecho_id`, `ano` | 10 anos |
| Gold | `trecho_id`, `ano`, `versao_feature` | Indefinida (versionada) |

### Integração com dados existentes

O pipeline de coleta em `dados_brutos/` alimenta diretamente a camada Bronze local. Na migração para produção, os Parquets existentes (~1,7 GB) são promovidos para Silver após validação de qualidade.

---

## 1.3 Feature Store

### Propósito
Centralizar features reutilizáveis entre treino e inferência, garantindo consistência temporal (point-in-time correctness) e evitando data leakage.

### Tecnologia
- **Feast** (open-source) com backend PostgreSQL + Redis (online store)

### Entidades e features

#### Entidade: `trecho_rodoviario`
| Feature | Tipo | Fonte | Janela temporal |
|---------|------|-------|-----------------|
| `acidentes_12m` | int | PRF | Rolling 12 meses |
| `mortos_12m` | int | PRF | Rolling 12 meses |
| `taxa_acidentes_por_vdm` | float | PRF + ANTT | Rolling 12 meses |
| `chuva_media_30d` | float | INMET | Rolling 30 dias |
| `vdm_atual` | float | ANTT | Último mês |
| `velocidade_media` | float | ANTT | Último mês |
| `qtd_pontes` | int | OSM | Estático |
| `qtd_tuneis` | int | OSM | Estático |
| `tipo_pista` | categorical | DNIT | Estático |
| `indice_degradacao` | float | Modelo pavimento | Última inferência |
| `score_criticidade` | float | Modelo criticidade | Última inferência |

#### Entidade: `segmento_temporal`
| Feature | Tipo | Descrição |
|---------|------|-----------|
| `mes` | int | Mês de referência |
| `estacao` | categorical | Verão / Outono / Inverno / Primavera |
| `fase_dia_acidentes` | categorical | Distribuição de acidentes por fase do dia |

### Fluxo Feast

```mermaid
sequenceDiagram
    participant SPARK as Spark ETL
    participant OFFLINE as Feast Offline Store<br/>(PostgreSQL)
    participant ONLINE as Feast Online Store<br/>(Redis)
    participant ML as Modelo ML
    participant API as API Inferência

    SPARK->>OFFLINE: Materializa features (batch)
    OFFLINE->>ONLINE: Push features atualizadas
    API->>ONLINE: get_online_features(trecho_id)
    ONLINE->>ML: Feature vector
    ML->>API: Predição + score
```

---

## 1.4 Banco Geoespacial (PostgreSQL + PostGIS)

### Propósito
Armazenar geometrias, realizar análises espaciais (buffer, interseção, proximidade) e servir camadas para QGIS e dashboards.

### Schema principal

```sql
-- Extensão
CREATE EXTENSION IF NOT EXISTS postgis;

-- Corredor rodoviário
CREATE TABLE corredor (
    id SERIAL PRIMARY KEY,
    br INTEGER NOT NULL,
    uf CHAR(2) NOT NULL,
    km_inicio NUMERIC(8,2),
    km_fim NUMERIC(8,2),
    geometria GEOMETRY(LineString, 4326),
    concessionaria VARCHAR(100)
);

-- Segmentos de 5 km
CREATE TABLE segmento (
    trecho_id VARCHAR(20) PRIMARY KEY,
    br INTEGER,
    km_inicio NUMERIC(8,2),
    km_fim NUMERIC(8,2),
    centroid GEOMETRY(Point, 4326),
    geometria GEOMETRY(LineString, 4326),
    tipo_pista VARCHAR(50),
    faixas SMALLINT,
    qtd_pontes INTEGER DEFAULT 0,
    qtd_tuneis INTEGER DEFAULT 0
);

-- Índices espaciais
CREATE INDEX idx_segmento_geom ON segmento USING GIST (geometria);
CREATE INDEX idx_segmento_centroid ON segmento USING GIST (centroid);

-- Acidentes georreferenciados
CREATE TABLE acidente (
    id BIGSERIAL PRIMARY KEY,
    data_ocorrencia TIMESTAMP,
    trecho_id VARCHAR(20) REFERENCES segmento(trecho_id),
    km NUMERIC(8,2),
    localizacao GEOMETRY(Point, 4326),
    mortos SMALLINT DEFAULT 0,
    feridos_graves SMALLINT DEFAULT 0,
    causa VARCHAR(200),
    condicao_meteorologica VARCHAR(50)
);

-- Sensores IoT implantados
CREATE TABLE sensor_iot (
    id SERIAL PRIMARY KEY,
    trecho_id VARCHAR(20) REFERENCES segmento(trecho_id),
    tipo VARCHAR(50),  -- radar, meteorologico, estrutural, camera_ia, vibracao, ponte
    localizacao GEOMETRY(Point, 4326),
    data_instalacao DATE,
    status VARCHAR(20),
    fabricante VARCHAR(100)
);

-- Scores de criticidade (resultado ML)
CREATE TABLE score_criticidade (
    trecho_id VARCHAR(20),
    data_calculo DATE,
    classe VARCHAR(20),  -- Baixa, Media, Alta, Muito_Alta
    score NUMERIC(5,4),
    modelo_versao VARCHAR(50),
    explicacao TEXT,
    PRIMARY KEY (trecho_id, data_calculo)
);
```

### Análises geoespaciais suportadas

| Análise | Função PostGIS | Uso |
|---------|---------------|-----|
| Atribuição de acidente a segmento | `ST_DWithin`, `ST_LineLocatePoint` | Mapear km → trecho_id |
| Buffer de corredor | `ST_Buffer` | Raio de estações INMET (30 km) |
| Densidade de pontes | `ST_Intersects` | Contagem OSM por segmento |
| Mapa de calor | `ST_ClusterKMeans` | Hotspots de acidentes |
| Rota mais próxima | `ST_ClosestPoint` | Posicionamento de sensores |

---

## 1.5 Data Warehouse Analítico

### Propósito
Suportar consultas analíticas de alto desempenho para dashboards executivos, relatórios ESG e auditorias regulatórias.

### Tecnologia
- **ClickHouse** (OLAP columnar) ou **PostgreSQL** com particionamento para volumes moderados
- **dbt** para transformações e documentação

### Modelo dimensional (Star Schema)

```mermaid
erDiagram
    FACT_ACIDENTES {
        bigint fact_id PK
        varchar trecho_id FK
        int data_id FK
        int acidentes
        int mortos
        int feridos_graves
        float severidade_score
    }

    FACT_TRAFEGO {
        bigint fact_id PK
        varchar trecho_id FK
        int data_id FK
        float vdm
        float velocidade_media
    }

    FACT_ESG {
        bigint fact_id PK
        varchar trecho_id FK
        int data_id FK
        float reducao_acidentes_est
        float reducao_co2_est
        float economia_manutencao
        float indice_seguranca
        float indice_esg
    }

    DIM_SEGMENTO {
        varchar trecho_id PK
        int br
        float km_inicio
        float km_fim
        varchar tipo_pista
        int qtd_pontes
        int qtd_tuneis
        varchar classe_criticidade
    }

    DIM_TEMPO {
        int data_id PK
        date data
        int ano
        int mes
        int trimestre
        varchar estacao
    }

    DIM_SENSOR {
        int sensor_id PK
        varchar tipo
        varchar fabricante
        date data_instalacao
    }

    FACT_ACIDENTES ||--o{ DIM_SEGMENTO : trecho_id
    FACT_ACIDENTES ||--o{ DIM_TEMPO : data_id
    FACT_TRAFEGO ||--o{ DIM_SEGMENTO : trecho_id
    FACT_ESG ||--o{ DIM_SEGMENTO : trecho_id
```

### KPIs materializados

| View | Atualização | Métricas |
|------|-------------|----------|
| `vw_kpi_seguranca_mensal` | Diária | Acidentes, mortos, taxa por 100M veículos-km |
| `vw_kpi_esg_trimestral` | Semanal | CO₂ evitado, economia manutenção, índice ESG |
| `vw_ranking_criticidade` | Após inferência ML | Top 20 trechos prioritários |
| `vw_roi_sensores` | Mensal | Custo vs. benefício por tipo de sensor |

---

## 1.6 Camada de Dados em Tempo Real

### Propósito
Processar telemetria de sensores IoT (radares, câmeras, estações meteorológicas, sensores estruturais) com latência sub-segundo para alertas e atualização de features online.

### Tecnologia
- **Apache Kafka** — message broker
- **Apache Flink** ou **Spark Structured Streaming** — processamento
- **Redis** — cache de features online (via Feast)
- **TimescaleDB** — séries temporais de telemetria

### Tópicos Kafka

| Tópico | Produtor | Consumidor | Formato |
|--------|----------|------------|---------|
| `iot.radar.velocidade` | Radares inteligentes | Flink → Feast | Avro |
| `iot.meteo.tempo-real` | Estações meteorológicas | Flink → Alertas | Avro |
| `iot.estrutural.vibracao` | Sensores de ponte | Flink → Manutenção | Avro |
| `iot.camera.eventos` | Câmeras com IA | Flink → Segurança | JSON |
| `ml.inferencia.resultados` | API ML | Dashboard, Agente | JSON |
| `ml.recomendacoes.iot` | Modelo IoT | Sistema de obras | JSON |

### Pipeline streaming

```mermaid
flowchart LR
    S1[Radar] --> K[Kafka]
    S2[Meteo] --> K
    S3[Estrutural] --> K
    K --> F[Flink Job]
    F --> TS[(TimescaleDB)]
    F --> R[Redis<br/>Online Features]
    F --> A[Alertas<br/>Slack/Teams]
    R --> API[API ML]
```

### SLAs de latência

| Fluxo | Latência alvo | Throughput |
|-------|---------------|------------|
| Telemetria → Feature Store | < 5 s | 10K eventos/s |
| Alerta crítico (ponte) | < 1 s | 100 eventos/s |
| Atualização dashboard | < 30 s | Batch micro |

---

## 1.7 Governança de dados

| Dimensão | Implementação |
|----------|---------------|
| **Linha de propriedade** | Data Steward por fonte (PRF, INMET, etc.) |
| **Catálogo** | DataHub ou OpenMetadata |
| **Classificação** | Público (dados abertos) / Interno / Restrito |
| **LGPD** | Dados de acidentes sem identificação pessoal |
| **Auditoria** | Log de acesso via Apache Ranger ou equivalente |
