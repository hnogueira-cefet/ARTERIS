# 4. Explainable AI (XAI) — Smart Sustainable Highways

## 4.1 Princípios

Toda recomendação do SSH deve ser **auditável e compreensível** por gestores, reguladores (ANTT, DNIT) e equipes de engenharia. Utilizamos duas técnicas complementares:

| Técnica | Escopo | Uso principal |
|---------|--------|---------------|
| **SHAP** (SHapley Additive exPlanations) | Explicação global e local | Ranking de importância de features; contribuição por predição |
| **LIME** (Local Interpretable Model-agnostic Explanations) | Explicação local | Narrativas em linguagem natural para trechos específicos |

---

## 4.2 Arquitetura XAI

```mermaid
flowchart LR
    MODEL[Modelo treinado] --> SHAP[SHAP Explainer]
    MODEL --> LIME[LIME Explainer]
    SHAP --> GLOBAL[Importância global<br/>das features]
    SHAP --> LOCAL[Contribuições<br/>por trecho]
    LIME --> NARR[Narrativa<br/>automática]
    GLOBAL --> DASH[Dashboard]
    LOCAL --> API[API REST]
    NARR --> AGENT[Agente<br/>Conversacional]
```

---

## 4.3 SHAP — Implementação

### Explainer por tipo de modelo

| Modelo | SHAP Explainer | Motivo |
|--------|---------------|--------|
| XGBoost (acidentes, pavimento) | `shap.TreeExplainer` | Exato e rápido para tree-based |
| CatBoost (criticidade, IoT) | `shap.TreeExplainer` | Suporte nativo |

### Exemplo de saída SHAP (trecho BR101_RJ_120_125)

```
Predição: Muito Alta (score=82.3)

Contribuições SHAP:
  mortos_lag1          +18.4  ████████████████████
  acidentes_media_3a   +14.2  ███████████████
  qtd_pontes           +11.7  ████████████
  chuva_media          + 8.3  ████████
  vdm                  + 6.1  ██████
  tipo_pista           + 3.2  ███
  temperatura_media    - 1.8  ██
  qtd_tuneis           + 0.5  █
```

### Visualizações geradas

| Plot | Tipo | Audiência |
|------|------|-----------|
| Summary plot (beeswarm) | Global | Cientistas de dados |
| Waterfall plot | Local (por trecho) | Gestores |
| Force plot | Local (interativo) | Dashboard web |
| Dependence plot | Global (por feature) | Engenheiros |

---

## 4.4 LIME — Implementação

### Configuração

```python
from lime.lime_tabular import LimeTabularExplainer

explainer = LimeTabularExplainer(
    training_data=X_train.values,
    feature_names=feature_names,
    class_names=["Baixa", "Media", "Alta", "Muito_Alta"],
    mode="classification",
    discretize_continuous=True,
)
```

### Geração de narrativa automática

O módulo `src/xai/narrator.py` converte explicações SHAP/LIME em texto:

```python
def gerar_narrativa(trecho_id: str, shap_values: dict, predicao: dict) -> str:
    fatores_positivos = sorted(
        [(k, v) for k, v in shap_values.items() if v > 0],
        key=lambda x: -x[1]
    )[:3]
    
    partes = []
    for feature, valor in fatores_positivos:
        partes.append(_traduzir_feature(feature, valor))
    
    classe = predicao["classe"]
    km = predicao["km_inicio"]
    
    return (
        f"O trecho {trecho_id} (km {km}) foi classificado como "
        f"prioridade **{classe}** devido a: "
        f"{'; '.join(partes)}."
    )
```

### Exemplos de narrativas

**Exemplo 1 — Criticidade Muito Alta:**
> "Este trecho foi priorizado devido ao **alto número de acidentes fatais** (18 mortos nos últimos 3 anos), **elevado VDM** (12.400 veículos/dia), **presença de 4 pontes** e **incidência recorrente de chuva** (média 0,22 mm/h). A combinação desses fatores eleva o score de criticidade para 82,3/100."

**Exemplo 2 — Recomendação IoT:**
> "Recomenda-se instalar **radar inteligente** e **câmera com IA** neste segmento porque 67% dos acidentes ocorrem em horário noturno com condição de chuva, e o VDM supera 8.000 veículos/dia. O **sensor estrutural** é indicado pela presença de ponte com mais de 30 anos."

**Exemplo 3 — Manutenção preditiva:**
> "O índice de degradação atingiu 74/100, impulsionado pelo alto volume de tráfego (VDM 15.200) e exposição à precipitação acima da média. Manutenção preventiva recomendada nos próximos **8 meses** para evitar custos corretivos 3,5× superiores."

---

## 4.5 Mapeamento feature → linguagem natural

| Feature técnica | Tradução PT-BR |
|-----------------|----------------|
| `mortos_lag1` | número de mortos no ano anterior |
| `acidentes_media_3a` | média de acidentes nos últimos 3 anos |
| `vdm` | volume diário médio de tráfego |
| `chuva_media` | incidência recorrente de chuva |
| `qtd_pontes` | presença de pontes |
| `qtd_tuneis` | presença de túneis |
| `taxa_mortalidade` | elevada taxa de mortalidade |
| `indice_degradacao` | degradação avançada do pavimento |
| `densidade_acidentes_km` | alta densidade de acidentes por km |
| `tipo_pista` | tipo de pista (duplicada/simples) |

---

## 4.6 Integração com API e Agente

### Endpoint de explicação

```
GET /api/v1/explain/{trecho_id}

Response:
{
  "trecho_id": "BR101_RJ_120_125",
  "predicao": {
    "classe_criticidade": "Muito_Alta",
    "score": 82.3,
    "acidentes_previstos": 14.2,
    "indice_degradacao": 74.0
  },
  "shap": {
    "mortos_lag1": 18.4,
    "acidentes_media_3a": 14.2,
    "qtd_pontes": 11.7,
    ...
  },
  "narrativa": "Este trecho foi priorizado devido ao alto número...",
  "recomendacoes_iot": [...],
  "modelo_versao": "criticidade_v3.0"
}
```

### Fluxo no agente conversacional

```mermaid
sequenceDiagram
    participant U as Usuário
    participant A as Agente IA
    participant API as API XAI
    participant ML as Modelo ML

    U->>A: Por que o km 120-125 foi priorizado?
    A->>API: GET /explain/BR101_RJ_120_125
    API->>ML: Inferência + SHAP
    ML->>API: Predição + explicações
    API->>A: JSON com narrativa
    A->>U: Resposta em linguagem natural
```

---

## 4.7 Governança de explicações

| Requisito | Implementação |
|-----------|---------------|
| Reprodutibilidade | SHAP values armazenados no MLflow como artefato |
| Versionamento | Explicações vinculadas à versão do modelo |
| Auditoria | Log de cada explicação gerada com timestamp e usuário |
| Acessibilidade | Narrativas em PT-BR, nível executivo |
| Conformidade | Explicações disponíveis para auditoria ANTT/DNIT |

---

## 4.8 Limitações e mitigação

| Limitação | Mitigação |
|-----------|-----------|
| SHAP é custoso para grandes volumes | Cache de explicações; batch offline |
| LIME pode ser instável | Média de 10 execuções; validação cruzada com SHAP |
| Features correlacionadas distorcem SHAP | Análise de correlação prévia; agrupamento |
| Proxy de degradação impreciso | Atualizar com dados reais de sensores IoT |
