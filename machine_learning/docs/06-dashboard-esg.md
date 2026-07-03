# 6. Dashboard Executivo ESG — Smart Sustainable Highways

## 6.1 Visão geral

O dashboard executivo ESG consolida indicadores de segurança, sustentabilidade e eficiência operacional em uma interface Power BI interativa, com mapas geoespaciais (QGIS/PostGIS) e drill-down por segmento.

```mermaid
flowchart TB
    DW[(Data Warehouse<br/>ClickHouse)] --> PBI[Power BI Service]
    POSTGIS[(PostGIS)] --> PBI
    MLFLOW[MLflow<br/>Scores ML] --> PBI
    API[API SSH<br/>Tempo real] --> PBI
    
    PBI --> P1[Página 1<br/>Visão Geral ESG]
    PBI --> P2[Página 2<br/>Mapa de Criticidade]
    PBI --> P3[Página 3<br/>Segurança Viária]
    PBI --> P4[Página 4<br/>Sustentabilidade]
    PBI --> P5[Página 5<br/>Investimentos IoT]
    PBI --> P6[Página 6<br/>Manutenção Preditiva]
```

---

## 6.2 Páginas do dashboard

### Página 1 — Visão Geral ESG

**KPIs principais (cards superiores):**

| KPI | Fórmula | Visualização |
|-----|---------|-------------|
| Redução estimada de acidentes | `(acidentes_baseline - acidentes_projetado) / acidentes_baseline × 100` | Card % com tendência |
| Redução de emissões CO₂ | `Σ (vdm × fator_emissao × reducao_congestionamento)` | Card ton/ano |
| Economia manutenção corretiva | `custo_corretivo_evitado - custo_preventivo` | Card R$ |
| Índice de segurança viária | `100 - (mortos / extensao_km × fator_normalizacao)` | Gauge 0-100 |
| Índice ESG rodoviário | `média ponderada(ODS 3, 9, 11, 12, 13)` | Gauge 0-100 |

**Gráficos:**
- Linha temporal: evolução dos 5 KPIs (2010–2025 + projeção)
- Radar chart: perfil ESG por dimensão (Social, Ambiental, Governança)
- Tabela: Top 10 trechos prioritários com score e classe

---

### Página 2 — Mapa de Criticidade

**Visualização geoespacial:**

| Camada | Fonte | Estilo |
|--------|-------|--------|
| Corredor BR-101/RJ | PostGIS `segmento.geometria` | Linha base cinza |
| Segmentos por criticidade | `score_criticidade` | Cor: verde → amarelo → laranja → vermelho |
| Acidentes fatais | PostGIS `acidente` (mortos > 0) | Pontos vermelhos |
| Sensores IoT instalados | PostGIS `sensor_iot` | Ícones por tipo |
| Pontes | OSM | Marcadores estruturais |

**Interação:**
- Clique no segmento → painel lateral com detalhes + narrativa XAI
- Filtros: classe de criticidade, ano, tipo de pista
- Tooltip: trecho_id, km, score, acidentes, recomendações IoT

**Integração QGIS:**
- Camadas exportadas via PostGIS → Power BI ArcGIS visual
- Alternativa: custom visual com GeoJSON embutido

---

### Página 3 — Segurança Viária

| Visualização | Tipo | Dados |
|-------------|------|-------|
| Acidentes por ano | Gráfico de barras empilhadas | PRF (mortos, feridos graves, leves) |
| Taxa de acidentes por 100M veículos-km | Linha temporal | Derivado PRF + ANTT |
| Distribuição por causa | Treemap | PRF `causa_acidente` |
| Acidentes × condição meteorológica | Heatmap | PRF + INMET |
| Acidentes × fase do dia | Gráfico de rosca | PRF `fase_dia` |
| Previsão de acidentes (ML) | Linha com intervalo de confiança | Modelo XGBoost |
| Comparativo antes/depois IoT | Gráfico de barras agrupadas | Simulação |

**KPIs:**
- Mortos por 100M veículos-km (meta: redução 30% até 2030)
- Taxa de acidentes com vítimas fatais
- Segmentos com zero mortes (últimos 12 meses)

---

### Página 4 — Sustentabilidade

| Indicador | Cálculo | Meta Arteris 2030 |
|-----------|---------|-------------------|
| CO₂ evitado (ton/ano) | Redução congestionamento × fator emissão | -15% |
| Consumo de asfalto evitado (ton) | Manutenção preditiva vs. corretiva | -25% |
| Energia renovável nos sensores IoT | % sensores com painel solar | 80% |
| Resíduos de manutenção reciclados | % materiais reciclados | 60% |
| Áreas verdes preservadas | km² ao longo do corredor | Monitoramento |

**Visualizações:**
- Waterfall chart: composição do índice ESG
- Mapa de calor: emissões por segmento
- Timeline: marcos de sustentabilidade

---

### Página 5 — Investimentos IoT

| Visualização | Descrição |
|-------------|-----------|
| Mapa de sensores recomendados | Por tipo e prioridade |
| Tabela de investimentos | trecho, sensores, custo, ROI, payback |
| Gráfico de Gantt | Cronograma de implantação |
| Funil de priorização | Trechos por classe → sensores → orçamento |
| ROI acumulado | Linha temporal de retorno |

**Filtros:**
- Tipo de sensor
- Faixa de investimento
- Classe de criticidade
- Status (recomendado / aprovado / instalado / operacional)

---

### Página 6 — Manutenção Preditiva

| Visualização | Descrição |
|-------------|-----------|
| Mapa de degradação | Segmentos coloridos por índice (0-100) |
| Timeline de manutenção | Próximas intervenções previstas |
| Custo evitado | Comparativo preventiva vs. corretiva |
| Alertas ativos | Sensores com leitura crítica |
| Tendência IRI | Evolução do índice de degradação |

---

## 6.3 Fórmulas dos indicadores ESG

### Índice de Segurança Viária (ISV)

```
ISV = 100 × (1 - (mortos_ano / (extensao_km × vdm × 365 × fator_escala)))

Onde:
  fator_escala = 0.000001 (normalização)
  ISV ∈ [0, 100]
  ISV > 70 = Bom | 40-70 = Atenção | < 40 = Crítico
```

### Índice ESG Rodoviário (IER)

```
IER = 0.30 × ISV_norm + 0.20 × I_ambiental + 0.20 × I_manutencao + 0.15 × I_inovacao + 0.15 × I_governanca

Onde:
  ISV_norm = ISV / 100
  I_ambiental = 1 - (emissao_co2 / emissao_baseline)
  I_manutencao = economia_preventiva / custo_total_manutencao
  I_inovacao = sensores_instalados / sensores_recomendados
  I_governanca = conformidade_normas / total_normas
```

### Redução estimada de acidentes

```
reducao_pct = Σ(trecho) [acidentes_baseline(trecho) × fator_eficacia_iot(trecho)] / Σ acidentes_baseline × 100

Fatores de eficácia por sensor:
  radar_inteligente: 0.15
  camera_ia: 0.12
  sensor_meteorologico: 0.08
  monitor_ponte: 0.05
  (combinados com fator de sinergia 1.2)
```

### Redução de CO₂

```
co2_evitado = Σ(trecho) [vdm(trecho) × km_extensao × fator_emissao_veiculo × reducao_congestionamento_pct]

fator_emissao_veiculo = 0.12 kg CO₂/veículo-km (média frota brasileira)
reducao_congestionamento_pct = 0.08 (8% com sensores IoT)
```

### Economia com manutenção corretiva

```
economia = Σ(trecho) [custo_corretivo_estimado(trecho) - custo_preventivo(trecho)]

custo_corretivo = indice_degradacao × vdm × custo_unitario_recapeamento
custo_preventivo = 0.35 × custo_corretivo (manutenção antecipada)
```

---

## 6.4 Atualização e refresh

| Fonte | Frequência | Método |
|-------|------------|--------|
| DW analítico | Diária (06:00) | Power BI scheduled refresh |
| Scores ML | Após cada inferência | API push dataset |
| Telemetria IoT | Tempo real (30s) | Streaming dataset |
| Mapas PostGIS | Semanal | DirectQuery |

---

## 6.5 Controle de acesso

| Perfil | Páginas | Ações |
|--------|---------|-------|
| Executivo | 1, 2, 4 | Visualização |
| Engenheiro | Todas | Visualização + drill-down |
| Analista ML | 3, 5, 6 | Visualização + exportação |
| Administrador | Todas | Configuração + publicação |

---

## 6.6 Exportação e relatórios

| Formato | Conteúdo | Frequência |
|---------|----------|------------|
| PDF executivo | Página 1 (KPIs ESG) | Mensal |
| Excel | Tabela de investimentos IoT | Sob demanda |
| GeoJSON | Mapa de criticidade | Semanal |
| API JSON | KPIs para integração | Tempo real |
