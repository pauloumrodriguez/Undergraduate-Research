-- Conta os tipos de documento, para saber como contar cada pedido uma só vez.
SELECT
  kind_code,
  application_kind,
  COUNT(*) AS n_publicacoes,
  COUNT(DISTINCT application_number) AS n_pedidos,
  COUNTIF(ARRAY_LENGTH(abstract_localized) > 0) AS n_com_resumo
FROM ic_br.br_publicacoes
GROUP BY kind_code, application_kind
ORDER BY n_publicacoes DESC;
