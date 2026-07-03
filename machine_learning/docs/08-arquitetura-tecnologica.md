# 8. Arquitetura Tecnológica — Smart Sustainable Highways

## 8.1 Stack tecnológico

```mermaid
flowchart TB
    subgraph INGEST["Ingestão"]
        AIRFLOW[Apache Airflow 2.8]
        KAFKA[Apache Kafka 3.6]
        CONNECT[Kafka Connect]
    end

    subgraph PROCESS["Processamento"]
        SPARK[Apache Spark 3.5]
        FLINK[Apache Flink 1.18]
        GEOPANDAS[GeoPandas]
    end

    subgraph STORAGE["Armazenamento"]
        MINIO[MinIO / S3]
        POSTGIS[PostgreSQL 16<br/>+ PostGIS 3.4]
        CLICKHOUSE[ClickHouse]
        REDIS[Redis 7]
        FEAST[Feast 0.38]
    end

    subgraph ML_STACK["Machine Learning"]
        MLFLOW[MLflow 2.12]
        XGB[XGBoost 2.0]
        CAT[CatBoost 1.2]
        SHAP[SHAP 0.45]
        LIME[LIME 0.2]
    end

    subgraph APP["Aplicação"]
        FASTAPI[FastAPI]
        LANGCHAIN[LangChain]
        PBI[Power BI]
        QGIS[QGIS 3.36]
    end

    subgraph INFRA["Infraestrutura"]
        DOCKER[Docker]
        K8S[Kubernetes]
        TERRAFORM[Terraform]
        GRAFANA[Grafana + Prometheus]
    end

    INGEST --> PROCESS --> STORAGE --> ML_STACK --> APP
    INFRA -.-> INGEST & PROCESS & STORAGE & ML_STACK & APP
```

---

## 8.2 Detalhamento por tecnologia

### Data Lake — MinIO / Amazon S3

| Aspecto | Especificação |
|---------|--------------|
| Formato | Apache Parquet (Snappy) |
| Catálogo | Apache Iceberg |
| Tamanho estimado | 5 GB (BR-101/RJ) → 500 GB (rede Arteris) |
| Versionamento | S3 versioning + Iceberg snapshots |
| Acesso | Spark via s3a://, boto3 para scripts Python |

### PostgreSQL + PostGIS

| Aspecto | Especificação |
|---------|--------------|
| Versão | PostgreSQL 16 + PostGIS 3.4 |
| Extensões | postgis, postgis_topology, pg_trgm |
| Conexão ML | psycopg2 / SQLAlchemy + GeoAlchemy2 |
| Conexão QGIS | Direct PostGIS connection |
| Backup | pg_dump diário + WAL archiving |
| HA | Patroni + etcd (3 nós) |

### Apache Spark

| Aspecto | Especificação |
|---------|--------------|
| Modo | Standalone (dev) / K8s operator (prod) |
| Workers | 3× (4 cores, 16 GB RAM) dev; 10× (8 cores, 32 GB) prod |
| Jobs principais | ETL Silver/Gold, feature engineering, batch scoring |
| Libs | sedona (geoespacial), delta-spark, spark-avro |

### Apache Kafka

| Aspecto | Especificação |
|---------|--------------|
| Brokers | 3 (prod) |
| Partições | 6 por tópico IoT |
| Retenção | 7 dias (tempo real), 30 dias (ML results) |
| Schema Registry | Confluent Schema Registry (Avro) |
| Connectors | MQTT Source, JDBC Sink (TimescaleDB) |

### MLflow

| Aspecto | Especificação |
|---------|--------------|
| Backend store | PostgreSQL |
| Artifact store | S3/MinIO |
| Registry | 4 modelos registrados (acidentes, criticidade, pavimento, iot) |
| Serving | MLflow Model Serving ou API custom FastAPI |
| Tracking URI | `http://mlflow.arteris.internal:5000` |

### XGBoost

| Modelo | Parâmetros principais |
|--------|----------------------|
| Acidentes (Poisson) | `max_depth=6, n_estimators=200, learning_rate=0.05` |
| Pavimento | `max_depth=5, n_estimators=150, learning_rate=0.08` |

### CatBoost

| Modelo | Parâmetros principais |
|--------|----------------------|
| Criticidade | `iterations=300, depth=6, learning_rate=0.05, loss_function=MultiClass` |
| IoT (multi-label) | `iterations=250, depth=5, loss_function=MultiLogloss` |

### GeoPandas + QGIS

| Uso | Ferramenta |
|-----|-----------|
| ETL geoespacial | GeoPandas + Shapely |
| Visualização analítica | QGIS (camadas PostGIS) |
| Mapas no dashboard | Power BI ArcGIS / custom GeoJSON visual |
| Análises | Buffer, spatial join, densidade, hotspot |

### Power BI

| Aspecto | Especificação |
|---------|--------------|
| Licença | Power BI Premium Per User |
| Fontes | ClickHouse (Import), PostGIS (DirectQuery), API (Streaming) |
| Refresh | Diário 06:00 BRT + streaming IoT |
| Publicação | Workspace "Arteris SSH ESG" |

### Kubernetes + Docker

| Aspecto | Especificação |
|---------|--------------|
| Orquestrador | Kubernetes 1.29 (EKS ou on-premise RKE2) |
| Container registry | Harbor / ECR |
| Namespaces | `ssh-data`, `ssh-ml`, `ssh-app`, `ssh-monitoring` |
| Ingress | NGINX Ingress Controller |
| Secrets | HashiCorp Vault / K8s Secrets |

---

## 8.3 Diagrama de deployment

```mermaid
flowchart TB
    subgraph INTERNET["Internet / Sensores"]
        IOT[Sensores IoT]
        USERS[Usuários]
    end

    subgraph DMZ["DMZ"]
        LB[Load Balancer<br/>NGINX]
        WAF[WAF]
    end

    subgraph K8S["Kubernetes Cluster"]
        subgraph NS_DATA["Namespace: ssh-data"]
            AIRFLOW_POD[Airflow]
            KAFKA_POD[Kafka]
            SPARK_POD[Spark]
        end

        subgraph NS_ML["Namespace: ssh-ml"]
            MLFLOW_POD[MLflow]
            API_POD[FastAPI]
            AGENT_POD[Agente IA]
        end

        subgraph NS_APP["Namespace: ssh-app"]
            PBI_GW[Power BI Gateway]
        end

        subgraph NS_MON["Namespace: ssh-monitoring"]
            GRAFANA_POD[Grafana]
            PROM[Prometheus]
        end
    end

    subgraph DATA_LAYER["Data Layer (VMs / Managed)"]
        PG[(PostgreSQL<br/>PostGIS)]
        CH[(ClickHouse)]
        S3[(MinIO/S3)]
        REDIS_D[(Redis)]
    end

    IOT --> WAF --> KAFKA_POD
    USERS --> WAF --> LB
    LB --> API_POD & AGENT_POD & PBI_GW
    K8S --> DATA_LAYER
```

---

## 8.4 Diagrama de rede lógica

```mermaid
flowchart LR
    subgraph ZONA1["Zona: Ingestão"]
        AF[Airflow]
        KC[Kafka Connect]
    end

    subgraph ZONA2["Zona: Processamento"]
        SP[Spark]
        FL[Flink]
    end

    subgraph ZONA3["Zona: Dados"]
        S3[S3/MinIO]
        PG[PostGIS]
        CH[ClickHouse]
        FS[Feast/Redis]
    end

    subgraph ZONA4["Zona: ML"]
        ML[MLflow]
        API[FastAPI]
    end

    subgraph ZONA5["Zona: Apresentação"]
        PBI[Power BI]
        AG[Agente]
        QG[QGIS]
    end

    ZONA1 -->|TLS 1.3| ZONA2
    ZONA2 -->|TLS 1.3| ZONA3
    ZONA3 -->|mTLS| ZONA4
    ZONA4 -->|HTTPS| ZONA5
```

---

## 8.5 MLOps — Boas práticas

| Prática | Implementação |
|---------|---------------|
| Versionamento de código | Git + GitFlow (main, develop, feature/*) |
| Versionamento de dados | DVC com remote S3 |
| CI/CD modelos | GitHub Actions: lint → test → train → register → deploy |
| Experiment tracking | MLflow com tags (corredor, versao_dados, autor) |
| Model registry | Staging → Production com aprovação manual |
| A/B testing | Shadow deployment via API gateway |
| Monitoramento drift | Evidently AI, semanal |
| Retreino automático | Airflow DAG mensal com trigger por drift |
| Reproducibilidade | Docker images versionadas, seed fixo |
| Documentação | Model cards em MLflow + docs/ |

### Pipeline CI/CD

```mermaid
flowchart LR
    A[git push] --> B[Lint + Tests]
    B --> C[Train model]
    C --> D{Métricas OK?}
    D -->|Sim| E[Register MLflow]
    D -->|Não| F[Alerta DS]
    E --> G[Deploy staging]
    G --> H[A/B test]
    H --> I{Aprovação}
    I -->|Sim| J[Deploy production]
    I -->|Não| F
```

---

## 8.6 DataOps — Boas práticas

| Prática | Implementação |
|---------|---------------|
| IaC | Terraform para toda infraestrutura |
| DAGs versionados | Airflow DAGs em Git, sync automático |
| Testes de dados | Great Expectations suites por camada |
| Monitoramento pipelines | Airflow UI + Grafana (task duration, failures) |
| Ambientes | dev (dados mascarados) / staging (subset) / prod |
| SLA ingestão | Batch < 4h; streaming < 5s |
| Disaster recovery | Backup S3 cross-AZ, RPO 24h, RTO 4h |
| Documentação | DataHub para catálogo e linhagem |

---

## 8.7 AIOps — Boas práticas

| Prática | Implementação |
|---------|---------------|
| Monitoramento inferência | Prometheus: latência p50/p99, throughput, errors |
| Alertas modelo | F1 < threshold → PagerDuty |
| Log de predições | Toda inferência logada com input/output/model_version |
| Feedback loop | Campo "acurácia percebida" no dashboard → retreino |
| Custo computacional | Tracking GPU/CPU horas por experimento |
| Segurança modelo | Modelos em registry privado, sem exposição pública |
| Explicabilidade obrigatória | Toda predição de criticidade gera SHAP artifact |

---

## 8.8 Requisitos de hardware (produção)

| Componente | Especificação | Qtd |
|------------|--------------|-----|
| K8s worker nodes | 8 vCPU, 32 GB RAM, 500 GB SSD | 5 |
| PostgreSQL/PostGIS | 8 vCPU, 64 GB RAM, 1 TB SSD | 3 (HA) |
| ClickHouse | 8 vCPU, 32 GB RAM, 2 TB SSD | 2 |
| Kafka brokers | 4 vCPU, 16 GB RAM, 500 GB SSD | 3 |
| MinIO | 4 vCPU, 16 GB RAM, 5 TB HDD | 4 |
| GPU (treino ML) | NVIDIA T4 16 GB | 1 |
| **Total estimado** | | ~R$ 45K/mês (cloud) |

---

## 8.9 Segurança

| Camada | Controle |
|--------|----------|
| Rede | VPC isolada, security groups, WAF |
| Autenticação | Azure AD / Keycloak SSO |
| Autorização | RBAC (K8s + API + Power BI) |
| Dados | Criptografia at-rest (AES-256) e in-transit (TLS 1.3) |
| Secrets | HashiCorp Vault |
| Auditoria | CloudTrail / audit logs PostgreSQL |
| LGPD | Dados de acidentes anonimizados (sem CPF/nome) |
