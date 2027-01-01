# Hashes do piloto de extração (etapa 5)

SHA-256 dos arquivos do piloto, registrados antes do passo seguinte. Os dados ficam fora do repositório; este arquivo permite conferir depois que não mudaram.

## Pacote congelado (30/12/2026, antes da rodada das 50)
| Arquivo | SHA-256 |
|---|---|
| `notebooks/piloto_qwen/congelado.json` | `b9297324ba287ac7417e6e083811369045782fe79c04770d68063436f7728729` |
| `amostra.csv` | `1522f12b794ce1d7aba3e933acda0cd2f5c748e1693d3f977b01644bb4740e64` |
| `src/etapa5_extracao.py` | `dbeed283a3f4d1a8d6d619dd1eb243af0e2980e0377538dfd6564a71461777a6` |
| `prompt_memes_v4.txt` | `785678e979772949de1ed70fcd8c8bfafc48760ec67dea7ed0ed551bcf9e4b1c` |

## Referência humana (congelada em 30/12/2026, antes de qualquer saída das 50)
| Arquivo | SHA-256 |
|---|---|
| `conferencia_humana_v2.csv` (as 20 patentes) | `67acc201db8736a5f495d01af300568093056e892705e7bf644d8bcbb6877c68` |
| `memes_humanos.csv` (lista humana) | `524c22a966029e9c13c584bcada0dc74e35cc8abfebf4a2c54d4c767135e1abf` |

## Rodada das 50 de avaliação (30/12/2026)
| Arquivo | SHA-256 |
|---|---|
| `avaliacao/v4/qwen3-8b/respostas.jsonl` | `67ef449a2123f32a2b7c1ae63a0154cddee4046d33df04398cfa8b9acd8cd60a` |
| `avaliacao/v4/qwen3-14b-awq/respostas.jsonl` | `be0746d8002879869476f4b650c9ec9b3951c6b5d3ef49885556d0caf5857bc2` |
| `avaliacao/v4/qwen3.5-9b/respostas.jsonl` | `d6fc33fdb8e770fa94d361a868b27202b63be84fbef6602f584a5f428add3e1c` |

## Planilha cega da conferência humana (gerada em 30/12/2026, antes do julgamento)
Gerada por `src/etapa5_planilha_cega.py` (semente 20261231, Python 3.14.5): 526 linhas nas 20 patentes.
| Arquivo | SHA-256 |
|---|---|
| `src/etapa5_planilha_cega.py` | `74a549eb3dae27de3438004e7a60c9bdda95320d6bb844e176c554b38bc1c451` |
| `planilha_cega.csv` (em branco) | `9f04ef3204f64ea1142d5f7cc76d10432f31b2b188765f7484f1967a117f91b1` |
| `textos_das_20.txt` (texto de apoio) | `8c92f37a7df10efaa755a35b0585acdc1916956da92e5a4b33f4a9233fca5a7d` |
| `origem.csv` (quem deu cada termo) | `848c538cc331157a243c8977f98ce1b25f41824d420d5ddc11568854249f9ea2` |

## Planilha julgada (congelada em 01/01/2027, antes de qualquer medida)
Conferida por `src/etapa5_medidas.py confere` sem nenhum problema; julgamento feito em 01/01/2027.
| Arquivo | SHA-256 |
|---|---|
| `planilha_julgada.csv` | `60f94c95ce6aa90e56733451093175c1f1aab86612e295028a31abcd7e9ba211` |
