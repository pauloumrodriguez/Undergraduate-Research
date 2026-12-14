-- Etapa 3, consulta 00: confere os nomes e tipos das colunas da tabela de publicações.
-- Custo: praticamente zero (lê só metadados).
-- Salvar o resultado como: resultados/etapa3/00_esquema.csv
SELECT column_name, data_type
FROM `patents-public-data.patents.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = 'publications'
ORDER BY ordinal_position;
