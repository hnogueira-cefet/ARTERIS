# Power BI — Especificação Dashboard ESG

## Workspace
- Nome: `Arteris SSH ESG`
- Licença: Premium Per User

## Fontes de dados

| Nome | Tipo | Conexão |
|------|------|---------|
| ssh_segmentos | Import | Parquet via Python script / API |
| ssh_scores | DirectQuery | PostgreSQL PostGIS |
| ssh_kpis_esg | Import | API `/api/v1/esg` |
| ssh_acidentes | Import | `dados_brutos/acidentes/` |

## Páginas

1. **Visão Geral ESG** — 5 KPI cards + radar chart + tabela top 10
2. **Mapa Criticidade** — ArcGIS/Shape Map com segmentos coloridos
3. **Segurança Viária** — barras, treemap, heatmap, previsão ML
4. **Sustentabilidade** — waterfall CO₂, indicadores ODS
5. **Investimentos IoT** — tabela custos, Gantt, funil
6. **Manutenção Preditiva** — mapa degradação, timeline

## Medidas DAX principais

```dax
Reducao Acidentes % = 
    DIVIDE(
        SUM(ssh_segmentos[acidentes_baseline]) - SUM(ssh_segmentos[acidentes_projetado]),
        SUM(ssh_segmentos[acidentes_baseline])
    )

Indice ESG = 
    0.30 * [ISV_norm] + 0.20 * [I_ambiental] + 0.20 * [I_manutencao] 
    + 0.15 * [I_inovacao] + 0.15 * [I_governanca]

CO2 Evitado (ton) = 
    SUMX(ssh_segmentos, ssh_segmentos[vdm] * 5 * 365 * 0.12 * 0.08 / 1000)
```

## Refresh
- Agendado: diário às 06:00 BRT
- Streaming: dataset `ssh_telemetria` via API push
