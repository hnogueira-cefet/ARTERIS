# 3. Machine Learning — Smart Sustainable Highways

## 3.1 Visão geral dos modelos

```mermaid
flowchart TB
    FEAT[Feature Store] --> M1[Modelo 1<br/>Predição Acidentes]
    FEAT --> M2[Modelo 2<br/>Classificação Criticidade]
    FEAT --> M3[Modelo 3<br/>Manutenção Preditiva]
    FEAT --> M4[Modelo 4<br/>Recomendação IoT]

    M1 --> REG[MLflow Registry]
    M2 --> REG
    M3 --> REG
    M4 --> REG

    REG --> INF[API Inferência]
    INF --> XAI[SHAP / LIME]
```

---

## 3.2 Modelo 1 — Predição de acidentes

### Objetivo
Prever a **quantidade de acidentes** e a **severidade** (mortos + feridos graves) por segmento e ano, permitindo antecipar hotspots de risco.

### Formulação

| Aspecto | Definição |
|---------|-----------|
| Tipo | Regressão (contagem) + Regressão (severidade) |
| Target primário | `acidentes` (contagem anual por segmento) |
| Target secundário | `mortos + feridos_graves` (índice de severidade) |
| Granularidade | trecho_id × ano |
| Horizonte | 1 ano à frente |

### Features de entrada

| Feature | Tipo | Origem |
|---------|------|--------|
| `acidentes_lag1` | int | PRF (ano anterior) |
| `acidentes_media_3a` | float | PRF (média 3 anos) |
| `mortos_lag1` | int | PRF |
| `vdm` | float | ANTT |
| `chuva_media` | float | INMET |
| `temperatura_media` | float | INMET |
| `qtd_pontes` | int | OSM |
| `qtd_tuneis` | int | OSM |
| `tipo_pista` | cat | DNIT |
| `densidade_acidentes_km` | float | Derivada |
| `taxa_mortalidade` | float | mortos / acidentes |

### Algoritmo

- **XGBoost Regressor** com `objective='count:poisson'` para contagem de acidentes
- **XGBoost Regressor** com `objective='reg:squarederror'` para severidade

### Métricas de avaliação

| Métrica | Target | Threshold mínimo |
|---------|--------|-----------------|
| MAE (acidentes) | Contagem | < 2.0 acidentes/segmento/ano |
| RMSE (acidentes) | Contagem | < 3.5 |
| R² (severidade) | Índice | > 0.65 |
| MAPE | Contagem | < 25% |

### Validação temporal

```
Train: 2010-2020 (11 anos)
Validation: 2021-2022 (2 anos)
Test: 2023-2025 (3 anos)

Estratégia: TimeSeriesSplit com expanding window
```

---

## 3.3 Modelo 2 — Classificação de criticidade

### Objetivo
Classificar cada segmento em **4 níveis de prioridade** para investimento em infraestrutura e sensores IoT.

### Classes

| Classe | Score | Critério composto | Ação recomendada |
|--------|-------|-------------------|------------------|
| **Baixa** | 0–25 | Poucos acidentes, baixo VDM, sem estruturas críticas | Monitoramento passivo |
| **Média** | 26–50 | Acidentes moderados ou VDM elevado | Sensores básicos (meteorológicos) |
| **Alta** | 51–75 | Alto índice de acidentes + estruturas | Radares + câmeras IA |
| **Muito Alta** | 76–100 | Mortos recorrentes + pontes + chuva | Pacote completo IoT + intervenção |

### Formulação do score de referência (ground truth)

```python
def calcular_score_criticidade(row):
    score = 0
    score += min(row["acidentes"] * 2, 30)          # max 30 pts
    score += min(row["mortos"] * 10, 30)             # max 30 pts
    score += min(row["vdm"] / 1000 * 10, 15)         # max 15 pts
    score += min(row["qtd_pontes"] * 3, 15)          # max 15 pts
    score += min(row["chuva_media"] * 20, 10)        # max 10 pts
    return min(score, 100)

def classificar(score):
    if score <= 25: return "Baixa"
    if score <= 50: return "Media"
    if score <= 75: return "Alta"
    return "Muito_Alta"
```

### Algoritmo

- **CatBoost Classifier** com `loss_function='MultiClass'`
- Vantagens: handling nativo de features categóricas, robustez a overfitting

### Métricas

| Métrica | Threshold |
|---------|-----------|
| F1-macro | > 0.75 |
| Recall classe "Muito Alta" | > 0.85 (minimizar falsos negativos) |
| Acurácia global | > 0.80 |

---

## 3.4 Modelo 3 — Manutenção preditiva de pavimento

### Objetivo
Prever o **índice de degradação do pavimento** (0–100) e estimar a **necessidade de manutenção** nos próximos 12–24 meses.

### Proxy de degradação (fase inicial)

Na ausência de dados de IRI (International Roughness Index) ou deflectometria, utiliza-se um **índice composto proxy**:

```python
def indice_degradacao_proxy(row):
    """Proxy baseado em variáveis disponíveis no dataset atual."""
    idx = 0
    anos_desde_pavimento = 2025 - 2010  # estimativa
    idx += min(anos_desde_pavimento * 2, 30)
    idx += min(row["vdm"] / 500 * 15, 25) if row["vdm"] > 0 else 10
    idx += min(row["acidentes"] * 1.5, 20)
    idx += 15 if row["qtd_pontes"] > 0 else 0
    idx += 10 if row["chuva_media"] > 0.2 else 0
    return min(idx, 100)
```

### Evolução futura

Com sensores IoT de vibração implantados, o modelo será recalibrado com dados reais de IRI e acelerômetros estruturais.

### Algoritmo

- **XGBoost Regressor** com `objective='reg:squarederror'`
- Output: `indice_degradacao` (0–100) + `meses_ate_manutencao` (regressão)

### Métricas

| Métrica | Threshold |
|---------|-----------|
| MAE | < 8 pontos no índice |
| R² | > 0.70 |

---

## 3.5 Modelo 4 — Recomendação IoT

### Objetivo
Sugerir automaticamente quais tipos de sensores IoT devem ser instalados em cada segmento prioritário.

### Tipos de sensores

| Sensor | Trigger principal | Benefício esperado |
|--------|-------------------|-------------------|
| **Radar inteligente** | VDM > 5.000 + acidentes velocidade | Redução 15% acidentes |
| **Estação meteorológica** | chuva_media > 0.15 + acidentes chuva | Alertas em tempo real |
| **Sensor estrutural** | qtd_pontes > 0 + idade > 30 anos | Prevenção colapso |
| **Câmera com IA** | acidentes > 10/ano + área urbana | Detecção incidentes |
| **Sensor de vibração** | indice_degradacao > 60 | Manutenção preditiva |
| **Monitor de ponte** | qtd_pontes > 2 + score > 75 | Conformidade DNIT |

### Formulação

- **CatBoost Multi-label Classifier** (6 labels binários)
- Cada label = necessidade de um tipo de sensor (0/1)

### Regras de negócio (pós-modelo)

```python
REGRAS_IOT = {
    "radar_inteligente": lambda r: r["vdm"] > 5000 or r["acidentes"] > 8,
    "sensor_meteorologico": lambda r: r["chuva_media"] > 0.15,
    "sensor_estrutural": lambda r: r["qtd_pontes"] > 0 and r["score_criticidade"] > 50,
    "camera_ia": lambda r: r["acidentes"] > 10,
    "sensor_vibracao": lambda r: r["indice_degradacao"] > 60,
    "monitor_ponte": lambda r: r["qtd_pontes"] > 2,
}
```

O modelo aprende padrões além das regras; as regras servem como **fallback** e **validação**.

### Output exemplo

```json
{
  "trecho_id": "BR101_RJ_120_125",
  "recomendacoes": {
    "radar_inteligente": {"necessario": true, "confianca": 0.92},
    "sensor_meteorologico": {"necessario": true, "confianca": 0.87},
    "sensor_estrutural": {"necessario": true, "confianca": 0.78},
    "camera_ia": {"necessario": true, "confianca": 0.85},
    "sensor_vibracao": {"necessario": false, "confianca": 0.34},
    "monitor_ponte": {"necessario": true, "confianca": 0.81}
  },
  "investimento_estimado_brl": 485000,
  "roi_estimado_anos": 3.2
}
```

---

## 3.6 Feature engineering

### Features derivadas

```python
FEATURES_DERIVADAS = {
    "taxa_mortalidade": "mortos / (acidentes + 1)",
    "taxa_gravidade": "(mortos + feridos_graves) / (acidentes + 1)",
    "acidentes_por_vdm": "acidentes / (vdm / 1000 + 1)",
    "indice_risco_meteo": "chuva_media * taxa_gravidade",
    "densidade_estrutural": "(qtd_pontes + qtd_tuneis) / extensao_km",
    "acidentes_tendencia": "acidentes - acidentes_lag1",
    "score_risco_composto": "weighted_sum(features_normalizadas)",
}
```

### Normalização

- Numéricas: `StandardScaler` ou `RobustScaler` (robusto a outliers)
- Categóricas: encoding nativo CatBoost / `pd.get_dummies` para XGBoost

---

## 3.7 Pipeline de treinamento (MLflow)

```mermaid
sequenceDiagram
    participant DEV as Data Scientist
    participant TRAIN as train_all.py
    participant MLF as MLflow
    participant REG as Model Registry
    participant API as API Inferência

    DEV->>TRAIN: Executa treinamento
    TRAIN->>MLF: log_params, metrics, artifacts
    TRAIN->>MLF: log_model (XGBoost/CatBoost)
    MLF->>REG: Register model v{N}
    DEV->>REG: Promote to Production
    REG->>API: Deploy model v{N}
```

### Experimentos MLflow

| Experimento | Modelos | Tags |
|-------------|---------|------|
| `ssh-acidentes` | XGBoost Poisson | `corredor=BR101_RJ` |
| `ssh-criticidade` | CatBoost MultiClass | `corredor=BR101_RJ` |
| `ssh-pavimento` | XGBoost Regressor | `corredor=BR101_RJ` |
| `ssh-iot` | CatBoost MultiLabel | `corredor=BR101_RJ` |

---

## 3.8 Monitoramento de modelos (MLOps)

| Monitoramento | Frequência | Ação |
|---------------|------------|------|
| Data drift (PSI) | Semanal | Alerta se PSI > 0.2 |
| Concept drift | Mensal | Retreino se F1 cai > 10% |
| Latência inferência | Contínuo | Alerta se p99 > 500ms |
| Feature freshness | Contínuo | Alerta se feature > 24h desatualizada |
| Bias por região | Trimestral | Relatório de equidade |
