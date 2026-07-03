# Roadmap de Implantação — Smart Sustainable Highways

## Visão geral

```mermaid
gantt
    title Roadmap SSH — BR-101/RJ (Arteris)
    dateFormat YYYY-MM
    axisFormat %b %Y

    section Fase 1 — Fundação
    Arquitetura e design           :done, f1a, 2026-06, 2026-07
    Pipeline coleta (existente)    :done, f1b, 2026-05, 2026-06
    Data Lake local (Bronze/Silver):f1c, 2026-07, 2026-08
    PostGIS setup                  :f1d, 2026-07, 2026-08
    Feature engineering v1         :f1e, 2026-08, 2026-09

    section Fase 2 — ML
    Modelo acidentes v1            :f2a, 2026-09, 2026-10
    Modelo criticidade v1          :f2b, 2026-09, 2026-10
    Modelo pavimento v1            :f2c, 2026-10, 2026-11
    Modelo IoT v1                  :f2d, 2026-10, 2026-11
    XAI (SHAP/LIME)                :f2e, 2026-11, 2026-12
    MLflow setup                   :f2f, 2026-09, 2026-10

    section Fase 3 — Aplicação
    API REST FastAPI               :f3a, 2026-11, 2026-12
    Agente conversacional v1       :f3b, 2026-12, 2027-01
    Dashboard Power BI v1          :f3c, 2026-12, 2027-02
    Mapas QGIS                     :f3d, 2027-01, 2027-02

    section Fase 4 — Produção
    Kubernetes deployment          :f4a, 2027-02, 2027-03
    Kafka + streaming IoT          :f4b, 2027-03, 2027-04
    Monitoramento MLOps            :f4c, 2027-03, 2027-04
    Piloto IoT (5 trechos)         :f4d, 2027-04, 2027-06

    section Fase 5 — Escala
    Expansão rede Arteris          :f5a, 2027-06, 2027-12
    Retreino com dados IoT reais   :f5b, 2027-06, 2027-09
    Certificação ESG               :f5c, 2027-09, 2027-12
```

---

## Fase 1 — Fundação de Dados (Jul–Set 2026)

### Objetivos
- Estabelecer infraestrutura de dados
- Migrar pipeline de coleta existente para arquitetura Medallion
- Configurar PostGIS com dados BR-101/RJ

### Entregáveis

| # | Entregável | Responsável | Critério de aceite |
|---|-----------|-------------|-------------------|
| 1.1 | Data Lake Bronze/Silver operacional | Data Engineering | 5 fontes ingeridas com DQ > 90% |
| 1.2 | PostGIS com 65 segmentos + 28K acidentes | Data Engineering | Queries espaciais < 2s |
| 1.3 | Feature Store (Feast) com 15 features | ML Engineering | Point-in-time correctness validado |
| 1.4 | Pipeline Airflow com 6 DAGs | Data Engineering | Execução automática mensal |
| 1.5 | Documentação de arquitetura (este repo) | Arquiteto | Aprovação stakeholders |

### Riscos

| Risco | Probabilidade | Impacto | Mitigação |
|-------|--------------|---------|-----------|
| Dados PRF incompletos (71,8% sem geo) | Alta | Médio | Imputação por segmento (já implementada) |
| VDM com baixa cobertura | Alta | Alto | KNN espacial + modelo de imputação |
| Atraso em infra cloud | Média | Alto | Docker Compose local como fallback |

---

## Fase 2 — Modelos de Machine Learning (Set–Dez 2026)

### Objetivos
- Treinar e validar 4 modelos preditivos
- Implementar XAI (SHAP/LIME)
- Configurar MLflow para experiment tracking

### Entregáveis

| # | Entregável | Métrica de sucesso |
|---|-----------|-------------------|
| 2.1 | Modelo acidentes v1 | MAE < 2.0, R² severidade > 0.65 |
| 2.2 | Modelo criticidade v1 | F1-macro > 0.75, Recall "Muito Alta" > 0.85 |
| 2.3 | Modelo pavimento v1 | MAE < 8 pontos |
| 2.4 | Modelo IoT v1 | F1-macro > 0.70 por label |
| 2.5 | XAI com narrativas automáticas | 100% predições explicadas |
| 2.6 | MLflow com 4 modelos registrados | Staging → Production workflow |

### Marcos

- **M2.1** (Out/2026): Primeiro modelo em staging com métricas validadas
- **M2.2** (Nov/2026): XAI operacional com narrativas em PT-BR
- **M2.3** (Dez/2026): Todos os 4 modelos em staging

---

## Fase 3 — Aplicação e Interface (Nov 2026 – Fev 2027)

### Objetivos
- API REST para inferência e explicações
- Agente conversacional funcional
- Dashboard executivo ESG

### Entregáveis

| # | Entregável | Critério de aceite |
|---|-----------|-------------------|
| 3.1 | API FastAPI com 8 endpoints | Latência p99 < 500ms |
| 3.2 | Agente conversacional v1 | 4 casos de uso funcionais, CSAT > 4.0 |
| 3.3 | Dashboard Power BI (6 páginas) | Refresh diário, mapa interativo |
| 3.4 | Camadas QGIS publicadas | 5 camadas temáticas |
| 3.5 | Documentação de API (OpenAPI) | Swagger UI acessível |

### Marcos

- **M3.1** (Dez/2026): API em staging com inferência end-to-end
- **M3.2** (Jan/2027): Demo do agente para diretoria
- **M3.3** (Fev/2027): Dashboard publicado no workspace Power BI

---

## Fase 4 — Produção e Piloto IoT (Fev–Jun 2027)

### Objetivos
- Deploy em Kubernetes
- Integração streaming com sensores IoT
- Piloto em 5 trechos prioritários

### Entregáveis

| # | Entregável | Critério de aceite |
|---|-----------|-------------------|
| 4.1 | Cluster K8s operacional | SLA 99.5%, auto-scaling |
| 4.2 | Kafka + 3 tópicos IoT | Latência < 5s end-to-end |
| 4.3 | Monitoramento MLOps (Grafana) | Dashboards de drift, latência, F1 |
| 4.4 | Piloto IoT em 5 trechos | Sensores instalados e telemetria ativa |
| 4.5 | Runbook operacional | Documentação de incidentes e recovery |

### Trechos piloto (top 5 criticidade)

| Trecho | Km | Classe | Sensores planejados |
|--------|-----|--------|-------------------|
| A definir pelo modelo | — | Muito Alta | Pacote completo |
| A definir pelo modelo | — | Muito Alta | Pacote completo |
| A definir pelo modelo | — | Muito Alta | Radar + câmera |
| A definir pelo modelo | — | Alta | Meteorológico + radar |
| A definir pelo modelo | — | Alta | Monitor ponte |

---

## Fase 5 — Escala e Certificação (Jun–Dez 2027)

### Objetivos
- Expandir para toda a rede Arteris
- Retreinar modelos com dados IoT reais
- Certificação ESG e conformidade regulatória

### Entregáveis

| # | Entregável |
|---|-----------|
| 5.1 | Expansão para 3+ corredores Arteris |
| 5.2 | Modelos v2 com dados IoT reais |
| 5.3 | Relatório ESG anual auditado |
| 5.4 | Conformidade ISO 39001 |
| 5.5 | Publicação dados abertos (transparência) |

---

## Equipe necessária

| Papel | Fase 1-2 | Fase 3-4 | Fase 5 |
|-------|----------|----------|--------|
| Arquiteto de Soluções | 1 | 1 | 1 |
| Data Engineer | 2 | 2 | 3 |
| ML Engineer | 2 | 2 | 3 |
| DevOps / SRE | 1 | 2 | 2 |
| Frontend / BI | — | 1 | 1 |
| Product Owner | 1 | 1 | 1 |
| **Total** | **7** | **9** | **11** |

---

## Investimento estimado

| Fase | Infra (R$/mês) | Equipe (R$/mês) | IoT (R$ único) | Total fase |
|------|---------------|-----------------|----------------|------------|
| 1 | 15.000 | 120.000 | — | R$ 405K |
| 2 | 20.000 | 140.000 | — | R$ 480K |
| 3 | 25.000 | 160.000 | — | R$ 555K |
| 4 | 45.000 | 180.000 | 2.500.000 | R$ 3.175K |
| 5 | 60.000 | 200.000 | 5.000.000 | R$ 4.580K |
| **Total** | | | | **~R$ 9,2M** |

*Estimativas preliminares para planejamento. Valores sujeitos a refinamento.*

---

## Critérios de go/no-go entre fases

| Transição | Critério |
|-----------|----------|
| Fase 1 → 2 | Data Lake operacional, DQ > 90%, PostGIS populado |
| Fase 2 → 3 | ≥ 3 modelos com métricas validadas, XAI funcional |
| Fase 3 → 4 | API estável, dashboard aprovado por diretoria |
| Fase 4 → 5 | Piloto IoT com 3 meses de telemetria, SLA cumprido |
| Fase 5 | ROI positivo demonstrado no piloto |

---

## Quick wins (primeiros 90 dias)

| Semana | Entrega | Valor |
|--------|---------|-------|
| 1-2 | Documentação arquitetural completa | Alinhamento stakeholders |
| 3-4 | Feature engineering v1 + EDA | Insights imediatos sobre hotspots |
| 5-6 | Modelo criticidade v1 (baseline) | Ranking dos 20 trechos mais críticos |
| 7-8 | XAI com narrativas | Justificativa auditável para investimentos |
| 9-10 | API MVP + endpoint /explain | Integração com sistemas existentes |
| 11-12 | Dashboard Power BI (páginas 1-2) | Visibilidade executiva |
