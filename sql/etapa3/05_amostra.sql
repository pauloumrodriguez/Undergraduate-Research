-- Etapa 3, consulta 05: 20 publicações de 2015 para olhar o texto com os próprios olhos.
-- Amostra fixa (ordem pelo hash do número), então rodar de novo traz as mesmas 20.
-- Salvar o resultado como: resultados/etapa3/05_amostra.csv
SELECT
  publication_number,
  kind_code,
  filing_date,
  priority_date,
  publication_date,
  family_id,
  (SELECT t.text FROM UNNEST(title_localized) AS t WHERE t.language = 'pt' LIMIT 1) AS titulo_pt,
  (SELECT a.text FROM UNNEST(abstract_localized) AS a WHERE a.language = 'pt' LIMIT 1) AS resumo_pt,
  (SELECT a.text FROM UNNEST(abstract_localized) AS a WHERE a.language = 'en' LIMIT 1) AS resumo_en,
  ARRAY_TO_STRING(ARRAY(SELECT i.code FROM UNNEST(ipc) AS i), '; ') AS ipcs,
  ARRAY_TO_STRING(ARRAY(SELECT CONCAT(h.name, ' (', IFNULL(h.country_code, '?'), ')')
                        FROM UNNEST(assignee_harmonized) AS h), '; ') AS depositantes
FROM ic_br.br_publicacoes
WHERE filing_date BETWEEN 20150101 AND 20151231
ORDER BY FARM_FINGERPRINT(publication_number)
LIMIT 20;
