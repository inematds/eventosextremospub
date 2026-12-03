# Open-Meteo lido em 03/12/2026

Janela de sexta 04/12 a quinta 10/12. Grade de 1,5° e coordenadas indicadas como longitude, latitude. Os máximos pontuais representam os pontos amostrados. A coleta usou a previsão `best_match` do [Open-Meteo](https://api.open-meteo.com/v1/forecast).

| Trecho | Ponto e arquivo bruto | Previsão |
|---|---|---|
| f1–f2 | Sul de MG (−46,5, −22,5), `om/prev15_grade.json` e `om/prev15_resumo.json` | 183,2 mm no período. Série 04 a 10/12 em mm: 2,6 / 27,2 / 48,7 / 75,9 / 2,6 / 2,6 / 23,6. Pico na segunda 07/12. Maior acumulado entre os pontos brasileiros da grade. |
| f4 | São Paulo capital, `om/prev15_capitais.json` | 44,4 mm no domingo 06/12, o maior total diário da capital no período. |
| f5 | Oeste do AM (−70,5, −4,5), `om/prev15_grade.json` e `om/prev15_resumo.json` | 172,9 mm no período. Série em mm: 10,4 / 75,9 / 8,8 / 16,8 / 28,2 / 23,8 / 9,0. Pico no sábado 05/12. |
| f6 | Interior do RJ (−43,5, −22,5), `om/prev15_grade.json` | Rajada de 80,3 km/h na segunda 07/12, a maior da grade na janela. |
| f7 | Teresina, `om/prev15_capitais.json` | Máxima de 40,0 °C na segunda 07/12, a maior entre capitais. Na grade, o extremo foi 40,7 °C no interior do PI na mesma segunda, em (−42, −6). |
| f8 | Sul do RS (−52,5, −31,5), `om/prev15_grade.json` | Mínima de 9,9 °C na sexta 04/12, a menor entre os pontos amostrados. |

O mapa usa `grade.semana.por_uf` de `om/prev15_resumo.json` para destacar os estados nas cenas de previsão, e a grade diária para as colunas. Nos avisos do INMET, a cor marca o polígono oficial.
