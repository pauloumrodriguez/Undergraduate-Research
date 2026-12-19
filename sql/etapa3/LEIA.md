# Etapa 3: conferência da base (Google Patents no BigQuery, publicações BR)

Registro do que fiz para saber se a base serve, **antes** de escolher o tema. Nenhuma decisão de método foi tomada aqui.

## O que fiz (console do BigQuery, modo sandbox, 14/12/2026)
1. Rodei `00_esquema.sql` para conferir os nomes das colunas.
2. Criei o conjunto de dados `ic_br` no meu projeto.
3. Rodei `01_criar_tabela_br.sql`, que copiou as publicações brasileiras para a tabela `br_publicacoes`. Processou 260 GB, dentro do limite de 300 GB que eu tinha definido.
4. Rodei `02`, `03`, `04` e `05` e salvei cada resultado em CSV.
5. Rodei `06_datas_de_publicacao.sql` para investigar por que o volume cai depois de 2020 (2021 = 73% da mediana de 2015–19; 2022 = 42%; 2023 = 4%).
6. Rodei `07_familias_com_resumo.sql` para medir quantas famílias de cada ano têm resumo em português, o que define até onde dá para recuar as janelas.

Anotei a data e os bytes processados de cada consulta, porque a tabela pública é atualizada de tempos em tempos.

## O que cada consulta respondeu
| Pergunta | Consulta |
|---|---|
| Quantas publicações BR por ano (2010–2024)? | 02 |
| Quantas têm resumo? Em que idioma? | 02, 04, 05 |
| Têm IPC/CPC e datas? | 02, 05 |
| Têm depositante com país? | 02, 05 |
| Como agrupar por família? | 02 (`n_familias`, `n_sem_familia`), 03 |
