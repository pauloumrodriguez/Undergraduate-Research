-- Verifica se o IPC do Google Patents é o original ou o reclassificado.
-- Usa só códigos de fora dos temas candidatos, para não antecipar a contagem por tema.
SELECT
  SUBSTR(kind_code, 1, 1) AS tipo_publicacao,
  publication_date < 20140101 AS publicada_ate_2013,
  COUNT(*) AS n_publicacoes,
  COUNTIF(ARRAY_LENGTH(ipc) > 0) AS n_com_ipc,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(ipc) AS i WHERE i.first)) AS n_com_first,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(ipc) AS i WHERE STARTS_WITH(i.code, 'F24J'))) AS n_f24j_extinta,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(ipc) AS i WHERE STARTS_WITH(i.code, 'F24S'))) AS n_f24s_nova,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(ipc) AS i WHERE STARTS_WITH(i.code, 'G16H'))) AS n_g16h_nova,
  COUNTIF(EXISTS(SELECT 1 FROM UNNEST(ipc) AS i WHERE STARTS_WITH(i.code, 'G06V'))) AS n_g06v_nova
FROM ic_br.br_publicacoes
WHERE application_kind = 'A'
  AND filing_date BETWEEN 20060101 AND 20101231
GROUP BY tipo_publicacao, publicada_ate_2013
ORDER BY tipo_publicacao, publicada_ate_2013;
