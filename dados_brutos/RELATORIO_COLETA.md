# Relatório de Coleta de Dados — BR-101/RJ (Arteris Fluminense)

**Projeto:** Rodovias Inteligentes — Priorização de Sensores IoT  
**Trecho:** BR-101/RJ entre Niterói e a divisa RJ/ES (km 0,0 – 320,1)  
**Data da coleta:** 26/06/2026  
**Sistema de coordenadas:** WGS84 (EPSG:4326)

---

## 1. Resumo executivo

| Indicador | Valor |
|-----------|-------|
| Volume total em disco | ~1,7 GB |
| Registros brutos coletados | ~1.027.000 |
| Dataset consolidado (ML) | 1.040 linhas |
| Segmentos rodoviários | 65 (blocos de 5 km) |
| Período temporal | 2010 – 2025 |
| Fontes oficiais integradas | 5 (PRF, INMET, DNIT, OSM, ANTT) |

O dataset final para modelagem está em:

```
dados_brutos/processados/br101_rj_segmentos_5km.parquet
```

---

## 2. Escopo geográfico

| Parâmetro | Valor |
|-----------|-------|
| Rodovia | BR-101 |
| Unidade federativa | RJ |
| Quilometragem inicial | 0,0 km (divisa RJ/ES) |
| Quilometragem final | 320,1 km (Ponte Presidente Costa e Silva — Niterói) |
| Concessionária | Autopista Fluminense (Arteris) |
| Tamanho do segmento | 5 km |
| Raio estações meteorológicas | 30 km do corredor |

---

## 3. Dados coletados por fonte

### 3.1 Acidentes rodoviários — PRF

| Item | Detalhe |
|------|---------|
| **Fonte** | [Dados Abertos da PRF](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf) |
| **Período** | 2010 – 2025 |
| **Arquivo consolidado** | `acidentes/acidentes_br101_rj_2010_2025.parquet` |
| **Total de registros** | **28.145** |
| **Municípios distintos** | 26 |
| **Faixa de km** | 0,0 – 320,1 |

**Vítimas registradas no trecho:**

| Tipo | Quantidade |
|------|------------|
| Mortos | 1.605 |
| Feridos graves | 3.709 |
| Feridos leves | 15.182 |

**Distribuição por ano:**

| Ano | Registros | Ano | Registros |
|-----|-----------|-----|-----------|
| 2010 | 3.094 | 2018 | 738 |
| 2011 | 3.668 | 2019 | 780 |
| 2012 | 3.638 | 2020 | 835 |
| 2013 | 3.523 | 2021 | 879 |
| 2014 | 3.051 | 2022 | 769 |
| 2015 | 2.014 | 2023 | 874 |
| 2016 | 1.207 | 2024 | 1.056 |
| 2017 | 993 | 2025 | 1.026 |

**Campos extraídos:** `data_inversa`, `horario`, `uf`, `br`, `km`, `municipio`, `latitude`, `longitude`, `causa_acidente`, `tipo_acidente`, `classificacao_acidente`, `mortos`, `feridos_graves`, `feridos_leves`, `condicao_metereologica`, `fase_dia`, `tipo_pista`, `tracado_via`, `uso_solo`, `ano`

**Qualidade:** 20.195 registros (71,8%) sem coordenadas geográficas válidas na base PRF. Coordenadas no dataset consolidado foram derivadas por mediana dos acidentes georreferenciados por segmento.

**Arquivos brutos:** 16 ZIPs anuais em `acidentes/brutos/` (~57 MB)

---

### 3.2 Dados meteorológicos — INMET

| Item | Detalhe |
|------|---------|
| **Fonte** | [INMET — Dados Históricos](https://portal.inmet.gov.br/dadoshistoricos) |
| **Período** | 2010 – 2025 |
| **Arquivo** | `meteorologia/meteorologia_br101_rj.parquet` |
| **Total de registros horários** | **881.376** |
| **Estações no raio de 30 km** | 12 (nomes únicos normalizados) |

**Estações utilizadas:**

- Campos / Campos dos Goytacazes
- Macaé
- Niterói
- Rio de Janeiro — Forte de Copacabana / Jacarepaguá / Vila Militar
- Saquarema / Saquarema — Sampaio Correia
- Silva Jardim

**Registros por ano:**

| Ano | Registros | Ano | Registros |
|-----|-----------|-----|-----------|
| 2010 | 35.040 | 2018 | 65.448 |
| 2011 | 35.040 | 2019 | 70.080 |
| 2012 | 35.136 | 2020 | 70.272 |
| 2013 | 35.040 | 2021 | 70.080 |
| 2014 | 35.040 | 2022 | 70.080 |
| 2015 | 40.968 | 2023 | 70.080 |
| 2016 | 52.704 | 2024 | 70.272 |
| 2017 | 56.016 | 2025 | 70.080 |

**Campos extraídos:** `data_hora`, `precipitacao`, `temperatura`, `umidade`, `vento`, `pressao`, `estacao`, `codigo_wmo`, `latitude`, `longitude`, `uf`, `ano`

**Médias globais no período:** precipitação 0,14 mm/h; temperatura 23,7 °C

**Arquivos brutos:** 16 ZIPs anuais em `meteorologia/brutos/` (~1,6 GB)

---

### 3.3 Infraestrutura rodoviária — DNIT (SNV)

| Item | Detalhe |
|------|---------|
| **Fonte** | [DNIT — Jurisdição de Vias (SNV)](https://servicos.dnit.gov.br/dadosabertos/) |
| **Versão** | SNV 202407A (Julho/2024) |
| **Arquivo** | `infraestrutura/infraestrutura_br101_rj.parquet` |
| **Total de trechos** | **62** |

**Composição por tipo de pista:**

| Tipo | Trechos |
|------|---------|
| Eixo Principal | 53 |
| Acesso | 9 |

**Campos extraídos:** `br`, `uf`, `tipo_pista`, `km_inicial`, `km_final`, `extensao_km`, `pavimento`, `administração`, `jurisdição`, `local_de_início`, `local_de_fim`, entre outros

**Observação:** O SNV não disponibiliza geometria vetorial nem quantidade de faixas nesta versão tabular.

---

### 3.4 Geometria e rede viária — OpenStreetMap

| Item | Detalhe |
|------|---------|
| **Fonte** | [OpenStreetMap](https://www.openstreetmap.org) via Overpass API |
| **Arquivos** | `osm/osm_br101_vias.parquet`, `osm/osm_br101_elementos.parquet`, `osm/br101_rj_corredor.geojson` |

| Tipo de feição | Quantidade |
|----------------|------------|
| Trechos de via (ways) | 807 |
| Pontes | 223 |
| Interseções | 56 |
| Túneis | 7 |
| **Total de elementos** | **286** |

**Campos das vias:** `osm_id`, `ref`, `highway`, `maxspeed`, `lanes`, `bridge`, `tunnel`, `geometria` (GeoJSON LineString)

---

### 3.5 Dados de tráfego — ANTT (Autopista Fluminense)

| Item | Detalhe |
|------|---------|
| **Fonte** | [Portal de Dados Abertos ANTT](https://dados.antt.gov.br) |
| **Concessionária** | Autopista Fluminense |
| **Arquivo** | `trafego/trafego_autopista_fluminense.parquet` |
| **Total de registros** | **117.529** |
| **Equipamentos de contagem** | 16 (SAT + radares) |
| **Período com dados** | 2022 – 2026 |

**Distribuição por origem:**

| Fonte interna | Registros |
|---------------|-----------|
| SAT (passagem individual) | 99.483 |
| Radar mensal consolidado | 13.357 |
| SAT mensal consolidado | 4.689 |

**Campos extraídos:** `concessionaria`, `identificador`, `rodovia`, `uf`, `km`, `municipio`, `latitude`, `longitude`, `data`, `tipo_veiculo`, `volume`, `faixa_velocidade`, `velocidade_estimada`, `ano`, `mes`, `fonte`

**Arquivos CSV brutos:** `volume_sat_af.csv` (~16 MB), `volume_sat_af_mensal.csv`, `volume_radar_af_mensal.csv` (~2 MB)

---

## 4. Dataset consolidado para Machine Learning

| Item | Valor |
|------|-------|
| **Arquivo** | `processados/br101_rj_segmentos_5km.parquet` |
| **Linhas** | 1.040 (65 segmentos × 16 anos) |
| **Acidentes agregados** | 28.145 |
| **CRS** | WGS84 |

### Schema

| Coluna | Descrição | Completude |
|--------|-----------|------------|
| `trecho_id` | Identificador do segmento (ex.: BR101_RJ_000_005) | 100% |
| `br` | Número da rodovia (101) | 100% |
| `km_inicio` | Km inicial do segmento | 100% |
| `km_fim` | Km final do segmento | 100% |
| `latitude` | Centróide WGS84 do segmento | 100% |
| `longitude` | Centróide WGS84 do segmento | 100% |
| `acidentes` | Contagem anual de acidentes | 100% |
| `mortos` | Total de mortos | 100% |
| `feridos_graves` | Total de feridos graves | 100% |
| `chuva_media` | Precipitação média anual (mm/h) | 100% |
| `temperatura_media` | Temperatura média anual (°C) | 100% |
| `vdm` | Volume diário médio estimado | 100%* |
| `velocidade_media` | Velocidade média estimada (km/h) | 3,2% |
| `tipo_pista` | Tipo de pista (DNIT) | 100% |
| `faixas` | Quantidade de faixas | 0% |
| `geometria` | GeoJSON do corredor | 100% |
| `pontes` | Contagem de pontes no segmento | 100% |
| `tuneis` | Contagem de túneis no segmento | 100% |
| `ano` | Ano de referência | 100% |

\* Campo numérico preenchido em 100% das linhas; valor > 0 em 34 linhas (segmentos com equipamento de contagem próximo).

### Agregações no consolidado

| Métrica | Valor |
|---------|-------|
| Segmentos com ≥ 1 acidente (em algum ano) | 1.029 linhas |
| Segmentos com VDM > 0 | 34 linhas |
| Total de pontes mapeadas (soma segmentos) | 3.568 |
| Total de túneis mapeados (soma segmentos) | 112 |

---

## 5. Inventário de arquivos

| Diretório | Tamanho | Conteúdo principal |
|-----------|---------|-------------------|
| `acidentes/` | 58 MB | Parquets anuais + consolidado + ZIPs brutos |
| `meteorologia/` | 1,6 GB | Parquet processado + ZIPs INMET brutos |
| `infraestrutura/` | 2,4 MB | SNV XLS original + Parquet filtrado |
| `osm/` | 532 KB | Vias, elementos e GeoJSON do corredor |
| `trafego/` | 19 MB | CSVs e Parquet ANTT |
| `processados/` | 48 KB | Dataset final Parquet + amostra CSV |
| `logs/` | 88 KB | Logs de execução e JSON de qualidade |
| **Total** | **~1,7 GB** | |

---

## 6. Logs e rastreabilidade

Cada execução do agente (`python coletar_dados.py`) gera:

- `logs/coleta_YYYYMMDD_HHMMSS.log` — log textual completo
- `logs/coleta_YYYYMMDD_HHMMSS_qualidade.json` — métricas por fonte (status, registros, observações)

Última execução bem-sucedida: **26/06/2026 00:44 UTC**

---

## 7. Limitações e observações de qualidade

1. **Coordenadas de acidentes (PRF):** 71,8% dos registros brutos sem lat/lon; centróides do consolidado usam mediana dos pontos georreferenciados por segmento.
2. **Meteorologia:** médias anuais replicadas para todos os segmentos (estações cobrem o corredor, sem interpolação espacial km a km).
3. **Tráfego (VDM):** cobertura espacial limitada aos 16 equipamentos SAT/radar da concessionária; dados disponíveis principalmente de 2022 em diante.
4. **Velocidade média:** derivada de faixas discretas dos radares; baixa cobertura (3,2%).
5. **Faixas:** não disponível no SNV tabular; campo vazio no consolidado.
6. **Pontes/túneis (OSM):** atribuição por faixa de latitude como proxy; pode haver sobreposição entre segmentos adjacentes.
7. **Queda de acidentes 2015+:** compatível com mudança do sistema BR-Brasil para BAT na PRF, não necessariamente redução real de ocorrências.

---

## 8. Como reproduzir a coleta

```bash
cd ARTERIS
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python coletar_dados.py
```

Para atualização parcial:

```bash
python coletar_dados.py --fontes prf inmet consolidar --ano-inicio 2024 --ano-fim 2025
```

---

*Relatório gerado automaticamente a partir dos arquivos em `dados_brutos/`.*
