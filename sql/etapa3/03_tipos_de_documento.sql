-- Etapa 3, consulta 03: tipos de documento (ex.: pedido publicado, patente concedida, modelo de utilidade).
-- Serve para decidir depois quais tipos entram e como contar um pedido uma só vez.
-- Salvar o resultado como: resultados/etapa3/03_tipos_de_documento.csv
SELECT
  kind_code,
  application_kind,
  COUNT(*) AS n_publicacoes,
  COUNT(DISTINCT application_number) AS n_pedidos,
  COUNTIF(ARRAY_LENGTH(abstract_localized) > 0) AS n_com_resumo
FROM ic_br.br_publicacoes
GROUP BY kind_code, application_kind
ORDER BY n_publicacoes DESC;
