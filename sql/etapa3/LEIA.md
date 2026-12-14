# Etapa 3 — conferir a base (Google Patents no BigQuery, publicações BR)

Objetivo: saber se a base serve, **antes** de escolher tema. Nada aqui decide método.

## Passo a passo (console do BigQuery, modo sandbox)
1. Rode `00_esquema.sql`. Salve o resultado (Salvar resultados → CSV) como `resultados/etapa3/00_esquema.csv` e envie. Se algum nome de coluna usado nas outras consultas não existir, as consultas são corrigidas antes de seguir.
2. Crie o conjunto de dados `ic_br` no seu projeto (painel Explorer → três pontinhos do projeto → Criar conjunto de dados → ID `ic_br`; local padrão). No sandbox, as tabelas expiram em cerca de 60 dias, e tudo bem.
3. Abra `01_criar_tabela_br.sql`, cole no editor **sem rodar** e veja "Esta consulta processará X GB". Anote o valor. Se passar de 300 GB, não rode e avise.
4. Rode `01`. Anote o tempo e o tamanho da tabela criada (aba Detalhes da tabela `br_publicacoes`).
5. Rode `02`, `03`, `04` e `05`, salvando cada resultado como CSV com o nome indicado no topo do arquivo.
6. Anote num arquivo `resultados/etapa3/registro.txt`: a data em que rodou, o GB processado de cada consulta e qualquer erro (mensagem exata). A tabela pública é atualizada de tempos em tempos; a data de execução identifica a versão usada.

Dica (lição antiga): cole o SQL de uma vez no editor; digitar consultas longas pode travar a aba.

## O que cada resposta decide depois
| Pergunta do roteiro | Consulta |
|---|---|
| Quantas publicações BR por ano (2010–2024)? | 02 |
| Quantas têm resumo? Em que idioma? | 02, 04, 05 |
| Têm IPC/CPC e datas? | 02, 05 |
| Têm depositante com país? | 02, 05 |
| Como agrupar por família? | 02 (`n_familias`, `n_sem_familia`), 03 |
