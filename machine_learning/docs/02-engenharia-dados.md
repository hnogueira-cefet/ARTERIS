# 2. Engenharia de Dados — Smart Sustainable Highways

## 2.1 Visão geral do pipeline

```mermaid
flowchart TB
    subgraph BATCH["Ingestão Batch (Airflow)"]
        D1[Download PRF/INMET/DNIT/ANTT]
        D2[Validação schema]
        D3[Normalização]
        D4[Carga Bronze]
    end

    subgraph STREAM["Ingestão Streaming (Kafka)"]
        S1[Conectores IoT]
        S2[Schema Registry]
        S3[Deserialização Avro]
    end

    subgraph PROCESS["Processamento (Spark)"]
        P1[Limpeza Silver]
        P2[Enriquecimento geo]
        P3[Agregação Gold]
        P4[Feature engineering]
    end

    subgraph QUALITY["Qualidade (Great Expectations)"]
        Q1[Validação]
        Q2[Alertas]
        Q3[Quarentena]
    end

    BATCH --> PROCESS
    STREAM --> PROCESS
    PROCESS --> QUALITY
    QUALITY --> FS[Feature Store]
```

---

## 2.2 Ingestão batch

### Orquestração — Apache Airflow

| DAG | Frequência | Fontes | Dependências |
|-----|------------|--------|--------------|
| `dag_ingest_prf` | Mensal | PRF Google Drive | — |
| `dag_ingest_inmet` | Mensal | INMET ZIPs | — |
| `dag_ingest_dnit` | Trimestral | DNIT SNV | — |
| `dag_ingest_osm` | Semestral | Overpass API | — |
| `dag_ingest_antt` | Mensal | Portal ANTT | — |
| `dag_consolidar_segmentos` | Após ingestões | Silver layers | Todas acima |
| `dag_materializar_features` | Diária | Gold layer | `dag_consolidar_segmentos` |

### Padrão de ingestão idempotente

```python
# Pseudocódigo do padrão de ingestão
def ingest_fonte(fonte: str, ano: int, particao: str):
    path_bronze = f"s3://lake/bronze/{fonte}/ano={ano}/"
    
    if objeto_existe(path_bronze) and not force_reload:
        log.info(f"Partição {particao} já ingerida — skip")
        return
    
    dados_brutos = download(fonte, ano)
    validar_schema(dados_brutos, schema_esperado[fonte])
    escrever_parquet(dados_brutos, path_bronze)
    registrar_linha_dados(fonte, ano, hash_md5(dados_brutos))
```

### Integração com pipeline existente

O módulo `src/collectors/` e `src/processing/consolidar.py` do repositório raiz serve como **referência de implementação** para a camada Bronze/Silver local. Na produção, esses scripts são containerizados e executados via Airflow.

---

## 2.3 Ingestão streaming

### Conectores Kafka

| Sensor | Protocolo | Tópico | Schema Avro |
|--------|-----------|--------|-------------|
| Radar inteligente | MQTT → Kafka Connect | `iot.radar.velocidade` | `RadarEvent.avsc` |
| Estação meteorológica | HTTP webhook | `iot.meteo.tempo-real` | `MeteoEvent.avsc` |
| Sensor estrutural | Modbus/TCP | `iot.estrutural.vibracao` | `VibracaoEvent.avsc` |
| Câmera IA | RTSP → Edge AI | `iot.camera.eventos` | `CameraEvent.avsc` |

### Spark Structured Streaming (exemplo)

```python
stream_df = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", "kafka:9092")
    .option("subscribe", "iot.radar.velocidade")
    .load()
)

parsed = stream_df.select(
    from_avro("value", "RadarEvent").alias("event")
).select(
    "event.trecho_id",
    "event.velocidade_media",
    "event.volume_hora",
    "event.timestamp"
)

query = (
    parsed
    .withWatermark("timestamp", "10 minutes")
    .groupBy("trecho_id", window("timestamp", "5 minutes"))
    .agg(avg("velocidade_media").alias("vel_media_5m"))
    .writeStream
    .format("feast")
    .option("feature_view", "trafego_tempo_real")
    .trigger(processingTime="30 seconds")
    .start()
)
```

---

## 2.4 Tratamento de dados faltantes

### Estratégias por campo (dataset BR-101/RJ)

| Campo | % faltante | Estratégia | Justificativa |
|-------|-----------|------------|---------------|
| `latitude/longitude` (PRF) | 71,8% | Imputação por mediana do segmento | Dados brutos PRF incompletos |
| `vdm` | ~97% (valor=0) | Modelo de imputação espacial (KNN geo) | Cobertura limitada ANTT |
| `velocidade_media` | 96,8% | Imputação por tipo de pista + VDM | Baixa cobertura radar |
| `faixas` | 100% | Inferência via OSM (`lanes` tag) | SNV não fornece |
| `chuva_media` | 0% (replicada) | Interpolação IDW espacial | Melhoria sobre média global |
| `tipo_pista` | 0% | Forward-fill por segmento | Estático no SNV |

### Pipeline de imputação

```mermaid
flowchart TD
    A[Dado faltante detectado] --> B{Tipo?}
    B -->|Numérico contínuo| C[KNN espacial<br/>k=5 vizinhos]
    B -->|Categórico| D[Moda do segmento<br/>ou vizinho mais próximo]
    B -->|Geográfico| E[Centróide do segmento<br/>via PostGIS]
    B -->|Temporal| F[Interpolação linear<br/>ou média sazonal]
    C & D & E & F --> G[Flag imputado=1]
    G --> H[Feature Store]
```

### Código de referência

```python
def imputar_vdm_knn(df: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    """Imputa VDM usando vizinhos geográficos mais próximos."""
    from sklearn.impute import KNNImputer
    
    coords = df[["latitude", "longitude"]].values
    vdm = df[["vdm"]].values
    
    mask_valido = vdm.flatten() > 0
    if mask_valido.sum() < k:
        return df
    
    imputer = KNNImputer(n_neighbors=k)
    df.loc[df["vdm"] == 0, "vdm"] = imputer.fit_transform(
        np.column_stack([coords, vdm])
    )[df["vdm"] == 0, -1]
    df["vdm_imputado"] = (df["vdm"] == 0).astype(int)
    return df
```

---

## 2.5 Qualidade de dados

### Framework — Great Expectations

| Expectativa | Campo | Regra | Ação se falhar |
|-------------|-------|-------|----------------|
| `expect_column_values_to_not_be_null` | `trecho_id` | 100% preenchido | Bloquear pipeline |
| `expect_column_values_to_be_between` | `km_inicio` | 0 ≤ km ≤ 320.1 | Quarentena |
| `expect_column_values_to_be_between` | `acidentes` | acidentes ≥ 0 | Corrigir automaticamente |
| `expect_column_pair_values_A_to_be_greater_than_B` | mortos ≤ acidentes | mortos ≤ acidentes | Alerta + revisão |
| `expect_column_values_to_be_in_set` | `tipo_pista` | {Eixo Principal, Acesso} | Mapear valor desconhecido |
| `expect_compound_columns_to_be_unique` | trecho_id + ano | Sem duplicatas | Deduplicar (manter mais recente) |
| `expect_column_geometries_to_be_valid` | `geometria` | GeoJSON válido | Reprocessar OSM |

### Score de qualidade por fonte

```
Score DQ = (expectativas_passed / expectativas_total) × 100

Thresholds:
  ≥ 95% → Promover para Silver
  80-94% → Promover com flag de atenção
  < 80%  → Quarentena + alerta ao Data Steward
```

### Métricas atuais (coleta 26/06/2026)

| Fonte | Score DQ | Observação |
|-------|----------|------------|
| PRF | 82% | Coordenadas incompletas |
| INMET | 98% | Completo |
| DNIT | 95% | Sem geometria |
| OSM | 97% | Completo |
| ANTT | 78% | Cobertura espacial limitada |

---

## 2.6 Enriquecimento geoespacial

### Processos Spark + GeoPandas

| Enriquecimento | Entrada | Saída | Ferramenta |
|----------------|---------|-------|------------|
| Segmentação por km | Acidentes (km) | trecho_id | `km_para_segmento()` |
| Atribuição espacial | Pontes OSM | qtd_pontes por segmento | PostGIS `ST_Intersects` |
| Buffer meteorológico | Estações INMET | chuva por segmento (IDW) | GeoPandas + scipy |
| Densidade de acidentes | Pontos PRF | acidentes/km | PostGIS `ST_Length` |
| Proximidade urbana | Uso do solo PRF | flag_area_urbana | Spatial join |
| Elevação | DEM (futuro) | declividade | Rasterio + PostGIS |

### Pipeline de enriquecimento

```python
def enriquecer_segmento(gdf_segmentos, gdf_pontes, gdf_acidentes):
    """Enriquece segmentos com contagens espaciais."""
    gdf = gdf_segmentos.copy()
    
    # Pontes no segmento
    joined = gpd.sjoin(gdf_pontes, gdf, predicate="within")
    gdf["qtd_pontes"] = joined.groupby("trecho_id").size()
    
    # Densidade de acidentes
    acc_joined = gpd.sjoin(gdf_acidentes, gdf, predicate="within")
    gdf["acidentes_total"] = acc_joined.groupby("trecho_id").size()
    gdf["extensao_km"] = gdf.geometry.length / 1000
    gdf["densidade_acidentes"] = gdf["acidentes_total"] / gdf["extensao_km"]
    
    return gdf
```

---

## 2.7 Versionamento e rastreabilidade

### Versionamento de dados

| Componente | Ferramenta | Granularidade |
|------------|-----------|---------------|
| Dados brutos | DVC (Data Version Control) | Por commit Git |
| Datasets processados | Delta Lake time-travel | Por versão de tabela |
| Features | Feast feature views (versionadas) | Por `feature_view.version` |
| Modelos | MLflow Model Registry | Por `model_version` |
| Código ETL | Git tags semânticas | Por release |

### Linhagem de dados (Data Lineage)

```mermaid
flowchart LR
    PRF[PRF Raw v2025.06] -->|consolidar.py v1.2| SILVER[Silver Acidentes]
    OSM[OSM v2025.06] -->|geo enrich v1.0| SILVER2[Silver Geometria]
    SILVER --> GOLD[Gold Segmentos 5km]
    SILVER2 --> GOLD
    GOLD -->|feature_eng v2.1| FEAT[Features ML v2.1]
    FEAT -->|train v3.0| MODEL[Modelo Criticidade v3.0]
```

### Metadados de rastreabilidade

Cada artefato carrega metadados:

```json
{
  "artefato": "br101_rj_segmentos_5km.parquet",
  "versao": "2025.06.26",
  "fontes": ["prf_2010_2025", "inmet_2010_2025", "dnit_snv_202407a", "osm_2025.06", "antt_2022_2026"],
  "pipeline": "dag_consolidar_segmentos",
  "commit_git": "abc123",
  "score_dq": 94.2,
  "registros": 1040,
  "hash_md5": "d4e5f6...",
  "responsavel": "data-engineering@arteris.com.br",
  "timestamp": "2026-06-26T03:44:00Z"
}
```

### Auditoria de transformações

| Evento | Registro | Retenção |
|--------|----------|----------|
| Ingestão | Airflow task log + XCom | 2 anos |
| Validação DQ | Great Expectations Data Docs | Indefinida |
| Transformação | Spark event log | 1 ano |
| Inferência ML | MLflow run + artefatos | Indefinida |
| Acesso a dados | Apache Ranger audit log | 5 anos (compliance) |

---

## 2.8 Boas práticas DataOps

| Prática | Implementação |
|---------|---------------|
| **Infrastructure as Code** | Terraform para S3, Kafka, PostgreSQL |
| **CI/CD de pipelines** | GitHub Actions: lint → test → deploy DAGs |
| **Ambientes isolados** | dev / staging / prod com dados mascarados em dev |
| **Monitoramento** | Grafana + Prometheus para latência e volume |
| **Schema evolution** | Avro Schema Registry com compatibilidade backward |
| **Disaster recovery** | Backup diário S3 cross-region, RPO 24h, RTO 4h |
| **Testes** | pytest para transformações; testes de regressão de schema |
