-- Etapa 3, consulta 04: combinações de idioma do resumo e do título (ex.: "pt", "en", "en+pt", "" = sem resumo).
-- Salvar o resultado como: resultados/etapa3/04_idiomas.csv
SELECT
  ARRAY_TO_STRING(ARRAY(SELECT DISTINCT a.language FROM UNNEST(abstract_localized) AS a ORDER BY 1), '+') AS idiomas_resumo,
  ARRAY_TO_STRING(ARRAY(SELECT DISTINCT t.language FROM UNNEST(title_localized) AS t ORDER BY 1), '+') AS idiomas_titulo,
  COUNT(*) AS n_publicacoes
FROM ic_br.br_publicacoes
GROUP BY idiomas_resumo, idiomas_titulo
ORDER BY n_publicacoes DESC;
