# Dados — Alerta da semana 25/12/2026 (janela 26/12/2026 a 01/01/2027)

Fonte da previsão: Open-Meteo forecast (best_match), lido em 25/12/2026 — https://open-meteo.com/
Arquivos: `om/prev15_resumo.json` (bloco `semana`), `om/prev15_grade.json` (dia a dia, grade de 1,5°), `om/prev15_capitais.json`.
Dias: sáb 26/12 · dom 27/12 · seg 28/12 · ter 29/12 · qua 30/12 · qui 31/12 · sex 01/01.

## Chuva prevista (vai ao ar)
| Lugar | Número | Dia | Arquivo |
|---|---|---|---|
| Ponto do oeste do RS (lat -30,0; lon -55,5) | 270,8 mm somados (no ar: "mais de 270 mm") | 26/12 a 01/01; 01/01 = 0,0 mm, então a soma fecha na quinta 31/12 | `prev15_resumo.json` → grade.semana.chuva_acumulada_top[0] |
| Mesmo ponto, dia a dia | 16,8 · 0,0 · **82,8** · 70,6 · 80,2 · 20,4 · 0,0 mm | pico na segunda 28/12; terça e quarta acima de 70 mm | `prev15_grade.json` |

Não vai ao ar (apoio): 2º ponto 168,9 mm (-30,0; -57,0), 3º 165,8 mm (-30,0; -54,0); Porto Alegre 103,9 mm na semana.

## Chuva já medida (vai ao ar)
| Lugar | Número | Fonte |
|---|---|---|
| Rosário do Sul (RS), estação Serra do Caverá | 158,6 mm em 24 h (última leitura 25/12/26 17:00) | CEMADEN, `pesquisa/bruto/resumo.json` → cemaden.top[0]; bruto `cemaden_getJson2_todas_ufs.json`; https://resources.cemaden.gov.br/graficos/interativo/getJson2.php?uf=RS |

Apoio: Sant'Ana do Livramento 128,8 mm, Bagé 107,4 mm, São Gabriel 101,8 mm em 24 h (CEMADEN).

## Avisos oficiais INMET (vão ao ar) — `pesquisa/bruto/inmet_avisos_ativos.json`, https://alertas2.inmet.gov.br/
| Aviso | Número | Vigência |
|---|---|---|
| 56864 Tempestade, Perigo Potencial (amarelo) | 2.681 cidades (geocodes únicos), 14 estados (GO, MG, PR, SC, PA, TO, MA, SP, MT, MS, RS, PI, RJ, BA); vento 40–60 km/h e granizo | domingo 27/12, 00:00 a 23:59 |
| 56826 Onda de Calor, Grande Perigo (vermelho) | 2.257 cidades | 23/12 12:25 até segunda 28/12 18:00 |

Apoio (não vai ao ar): hoje 25/12, aviso 56858 de Acumulado de Chuva, Grande Perigo, em 20 cidades do RS; 56842 Tempestade laranja em 66 cidades do RS no sábado até 12:00; tempestade amarela no Sul também em 26, 28 e 29/12.

## Calor previsto (vai ao ar)
| Lugar | Número | Dia | Arquivo |
|---|---|---|---|
| Cuiabá (capital) | 41,2 °C | quinta 31/12 (maior da semana entre as capitais) | `prev15_capitais.json`; capitais.semana.calor_top[0] |
| Ponto do interior de SP (lat -21,0; lon -51,0) | 42,9 °C | sexta 01/01/2027 (maior da grade) | `prev15_grade.json`; grade.semana.calor_top[0] |

## Vento previsto (vai ao ar)
| Lugar | Número | Dia | Arquivo |
|---|---|---|---|
| Ponto de Mato Grosso (lat -13,5; lon -52,5, leste do estado) | rajada de 71,3 km/h | segunda 28/12 (maior da grade) | grade.semana.rajada_top[0] |
