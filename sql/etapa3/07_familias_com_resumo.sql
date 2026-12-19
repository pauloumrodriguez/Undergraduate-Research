-- Conta as famílias com resumo em português por ano de depósito, para definir as janelas do estudo.
SELECT
  DIV(filing_date, 10000) AS ano_deposito,
  application_kind,
  COUNT(DISTINCT family_id) AS n_familias,
  COUNT(DISTINCT IF(EXISTS(SELECT 1 FROM UNNEST(abstract_localized) AS a
                           WHERE a.language = 'pt' AND LENGTH(a.text) > 0), family_id, NULL)) AS n_familias_com_resumo_pt,
  COUNT(DISTINCT IF(ARRAY_LENGTH(ipc) > 0, family_id, NULL)) AS n_familias_com_ipc,
  COUNT(DISTINCT IF(EXISTS(SELECT 1 FROM UNNEST(assignee_harmonized) AS h WHERE h.country_code = 'BR'),
                    family_id, NULL)) AS n_familias_algum_depositante_br
FROM ic_br.br_publicacoes
WHERE filing_date BETWEEN 20050101 AND 20211231
  AND application_kind IN ('A', 'U')
GROUP BY ano_deposito, application_kind
ORDER BY ano_deposito, application_kind;
