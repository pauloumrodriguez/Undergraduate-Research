-- Conta as publicações por mês desde 2018, para saber se a queda depois de 2020 vem da base.
SELECT
  DIV(publication_date, 100) AS ano_mes_publicacao,
  COUNT(*) AS n_publicacoes,
  COUNTIF(filing_date >= 20200101) AS n_depositadas_2020_ou_depois,
  COUNTIF(kind_code IN ('A2', 'A', 'U2', 'U')) AS n_pedidos_publicados,
  COUNTIF(kind_code IN ('B1', 'Y1')) AS n_concessoes,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(assignee_harmonized) AS h WHERE h.country_code = 'BR')) AS n_algum_depositante_br
FROM ic_br.br_publicacoes
WHERE publication_date >= 20180101
GROUP BY ano_mes_publicacao
ORDER BY ano_mes_publicacao;
