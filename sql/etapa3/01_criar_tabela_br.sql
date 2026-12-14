-- Etapa 3, consulta 01: copia só as publicações brasileiras para uma tabela pequena.
-- Lê a tabela grande UMA vez; as consultas seguintes leem só a tabela pequena (custo baixo).
-- ANTES de rodar: o editor mostra "Esta consulta processará X GB". Anote esse valor.
-- Se passar de 300 GB, NÃO rode: avise antes (a cota gratuita é de 1 TB por mês).
-- Requer o conjunto de dados `ic_br` criado no seu projeto (ver LEIA.md).
-- Período amplo de propósito (2005–2026), só para conferir a base; o recorte do estudo vem depois.
CREATE OR REPLACE TABLE ic_br.br_publicacoes AS
SELECT
  publication_number,
  application_number,
  country_code,
  kind_code,
  application_kind,
  family_id,
  publication_date,
  filing_date,
  grant_date,
  priority_date,
  title_localized,
  abstract_localized,
  ARRAY(SELECT AS STRUCT i.code, i.first, i.inventive FROM UNNEST(ipc) AS i) AS ipc,
  ARRAY(SELECT AS STRUCT c.code, c.first, c.inventive FROM UNNEST(cpc) AS c) AS cpc,
  assignee_harmonized,
  inventor_harmonized
FROM `patents-public-data.patents.publications`
WHERE country_code = 'BR'
  AND filing_date BETWEEN 20050101 AND 20261231;
