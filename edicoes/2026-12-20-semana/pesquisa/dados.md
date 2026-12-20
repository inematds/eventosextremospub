# Dados da edição · 20/12/2026

Open-Meteo Forecast, best_match, consultado em 20/12/2026. Coleta https://api.open-meteo.com/v1/forecast. O consolidado está em `../om/prev15_resumo.json`, a série diária em `../om/prev15_grade.json` e as capitais em `../om/prev15_capitais.json`. Os números da fala correspondem a pontos da grade de 1,5°, em ordem longitude, latitude.

| Fala | Ponto ou cobertura | Período | Dado |
|---|---|---|---|
| f1 | Sul do RS (−54, −31,5) | 21–27/12 | 155,0 mm previstos, maior acumulado entre os pontos da grade na semana. Série 0,1 + 4,5 + 14,8 + 43,5 + 59,9 + 32,2 + 0,0 mm. |
| f2 | Mesmo ponto | 24–25/12 | 43,5 mm na quinta (véspera) e 59,9 mm na sexta (Natal), pico diário do ponto na semana. |
| f3 | Oeste do PR (−54, −24) | 24/12 | 72,0 km/h de rajada, maior valor da grade na semana. |
| f4 | Centro de MG (−43,5, −19,5) | 26/12 | Mínima de 15,3 °C, menor valor da grade na semana. |
| f5 | Norte do AM (−60, −1,5) | 21–27/12 | 126,1 mm previstos, dos quais 77,7 mm na quinta (24/12), o pico diário do ponto. |
| f6 | Pantanal de MS (−57, −19,5) | 25/12 | Máxima prevista de 41,2 °C, maior valor da grade na semana. |
| f7 | Oeste da BA (−43,5, −13,5) | 25/12 | Máxima prevista de 40,8 °C. |
| f8 | INMET, avisos 56780 e 56774 | 20–21/12 | aviso amarelo de tempestade de domingo (56780) até 23h59. Na segunda, outro aviso amarelo (56774) abrange 1.352 municípios em partes de AC, AM, ES, GO, MG, MS, MT, RJ, RO e SP; vigência 00h–23h59. |
| f9–f10 | Sul do RS (−52,5, −31,5) | 28/12/2026–04/01/2027 | Tendência de 165,8 mm neste ponto mais a leste, maior acumulado projetado na grade para o intervalo. Pode mudar. |

Avisos brutos em `bruto/inmet_avisos_ativos.json` e `bruto/resumo.json`; consulta em 20/12/2026. Portal oficial https://alertas2.inmet.gov.br/. As datas na tela correspondem ao calendário da edição. A pintura por UF usa o maior acumulado ou a maior temperatura entre os pontos de cada estado. Colunas representam valores pontuais.

Fundo geográfico estático Blue Marble, da NASA GIBS, reutilizado da edição de 13/12. Arquivo `../sat/web/mundo.jpg`. <https://www.earthdata.nasa.gov/data/tools/gibs>
