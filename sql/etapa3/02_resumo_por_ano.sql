-- Etapa 3, consulta 02: o que a base BR tem, por ano de depósito.
-- Responde: volume; resumo (e em que idioma); IPC/CPC; datas; país do depositante; família.
-- Unidade: publicação (um mesmo pedido pode ter mais de uma publicação, ex.: pedido e concessão).
-- Salvar o resultado como: resultados/etapa3/02_resumo_por_ano.csv
SELECT
  DIV(filing_date, 10000) AS ano_deposito,
  COUNT(*) AS n_publicacoes,
  COUNT(DISTINCT application_number) AS n_pedidos,
  COUNT(DISTINCT family_id) AS n_familias,
  COUNTIF(family_id IS NULL OR family_id = '-1') AS n_sem_familia,
  COUNTIF(ARRAY_LENGTH(abstract_localized) > 0) AS n_com_resumo,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(abstract_localized) AS a WHERE a.language = 'pt')) AS n_resumo_pt,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(abstract_localized) AS a WHERE a.language = 'en')) AS n_resumo_en,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(title_localized) AS t WHERE t.language = 'pt')) AS n_titulo_pt,
  COUNTIF(ARRAY_LENGTH(ipc) > 0) AS n_com_ipc,
  COUNTIF(ARRAY_LENGTH(cpc) > 0) AS n_com_cpc,
  COUNTIF(priority_date > 0) AS n_com_data_prioridade,
  COUNTIF(publication_date > 0) AS n_com_data_publicacao,
  COUNTIF(grant_date > 0) AS n_com_data_concessao,
  COUNTIF(ARRAY_LENGTH(assignee_harmonized) > 0) AS n_com_depositante,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(assignee_harmonized) AS h
                 WHERE h.country_code IS NOT NULL AND h.country_code != '')) AS n_depositante_com_pais,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(assignee_harmonized) AS h WHERE h.country_code = 'BR')) AS n_algum_depositante_br
FROM ic_br.br_publicacoes
GROUP BY ano_deposito
ORDER BY ano_deposito;
