CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS segmento (
    trecho_id VARCHAR(20) PRIMARY KEY,
    br INTEGER NOT NULL,
    km_inicio NUMERIC(8,2),
    km_fim NUMERIC(8,2),
    centroid GEOMETRY(Point, 4326),
    geometria GEOMETRY(LineString, 4326),
    tipo_pista VARCHAR(50),
    faixas SMALLINT,
    qtd_pontes INTEGER DEFAULT 0,
    qtd_tuneis INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS score_criticidade (
    trecho_id VARCHAR(20) REFERENCES segmento(trecho_id),
    data_calculo DATE,
    classe VARCHAR(20),
    score NUMERIC(5,2),
    modelo_versao VARCHAR(50),
    explicacao TEXT,
    PRIMARY KEY (trecho_id, data_calculo)
);

CREATE TABLE IF NOT EXISTS sensor_iot (
    id SERIAL PRIMARY KEY,
    trecho_id VARCHAR(20) REFERENCES segmento(trecho_id),
    tipo VARCHAR(50),
    localizacao GEOMETRY(Point, 4326),
    data_instalacao DATE,
    status VARCHAR(20) DEFAULT 'planejado'
);

CREATE INDEX IF NOT EXISTS idx_segmento_geom ON segmento USING GIST (geometria);
CREATE INDEX IF NOT EXISTS idx_sensor_loc ON sensor_iot USING GIST (localizacao);
