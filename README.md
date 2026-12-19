# Previsão de convergência tecnológica com redes de memes em patentes brasileiras

Iniciação Científica — Sistemas de Informação, EACH-USP.

## Objetivo
Meu objetivo é prever quais tecnologias vão convergir (aparecer juntas em patentes futuras) usando **memes extraídos do texto das patentes por um modelo de linguagem**, em vez de só códigos de classificação (IPC). Parto de Zhu et al. (2026, *Scientometrics*) e uso o protocolo de previsão de ligações de Kochan et al. (2024, SBBD) e a leitura de patentes do LLM-EIDT (Ding & Lu, 2026, preprint), aplicados a patentes depositadas no Brasil.

## Estrutura
| Pasta | Conteúdo |
|---|---|
| `sql/` | consultas ao Google Patents Public Data (BigQuery) que geram os dados |
| `src/` | código Python (contagens, redes, métricas) |
| `notebooks/` | notebooks para rodar no Google Colab (extração com o modelo de linguagem) |
| `tests/` | testes do código |
| `docs/` | regras de extração e documentação do método |

Os dados e resultados brutos não ficam no repositório; ficarão disponíveis numa pasta externa, com os hashes e as consultas que os geraram.

## Estado
Concluí a conferência da base de dados (etapa 3). Estou na etapa 4: escolha do tema e contagem das patentes.
