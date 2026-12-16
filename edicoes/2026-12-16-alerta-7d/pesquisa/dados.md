# Open-Meteo · 17 a 23/12/2026

Previsão best_match lida em 16/12/2026. Fonte [Open-Meteo](https://open-meteo.com/en/docs). Arquivos brutos em `../om/prev15_grade.json` (grade de 1,5°), `../om/prev15_capitais.json` e `../om/prev15_resumo.json`, blocos `grade.semana` e `capitais.semana`. Coordenadas abaixo em longitude, latitude. Os acumulados foram conferidos pela soma dos sete valores diários.

| Local | Variável | Valor previsto e período |
|---|---|---|
| Oeste do RS, ponto de grade ao sul de Uruguaiana (−57, −30) | Chuva | 143,7 mm de quinta 17 a quarta 23, maior soma da grade no Brasil. Série diária: 0,0 / 30,0 / 16,5 / 2,1 / 8,8 / 33,5 / 52,8 mm. Maior volume diário nesse ponto: 52,8 mm na quarta 23. |
| Região de Ijuí, ponto gaúcho (−54, −28,5) | Chuva | 137,4 mm no período, com 71,9 mm no sábado 19. |
| Manaus, capital | Chuva | 92,6 mm de quinta 17 a quarta 23. Série: 6,1 / 9,6 / 16,6 / 6,0 / 9,3 / 28,2 / 16,8 mm. Maior volume diário na terça 22, 28,2 mm. |
| Sul do Amazonas, ponto (−63, −6) | Chuva | 112,0 mm no período, com maior volume diário na segunda 21, 22,8 mm. |
| Porto Alegre, capital | Chuva | 97,2 mm no período, com 61,2 mm na quarta 23. |
| Norte do interior baiano, ponto (−42, −10,5) | Temperatura máxima | 41,1 °C na quinta 17, maior máxima da grade na janela. |
| Interior do Ceará, ponto (−39, −6) | Rajada máxima | 68,8 km/h na quinta 17, maior rajada da grade na janela. |
| Oeste de Santa Catarina, ponto (−52,5, −27) | Temperatura mínima | 13,3 °C na quinta 17, menor mínima da grade na janela. |

Os acumulados são pontuais ou da capital indicada. As cores estaduais usam máximos/mínimos por UF apenas como escala visual. O campo `por_uf.RS.chuva_max` vem arredondado para 144 e não é usado como número editorial.

A coleta curta em `bruto/openmeteo_capitais_3d.json` confirma os valores de Manaus entre 17 e 22/12. A parcela de 23/12 vem da previsão completa. CEMADEN, METAR e focos do INPE são dados de observação do resumo bruto e não entram nos números previstos. A coleta horária de estações do INMET ficou sem dados, conforme `bruto/inmet_estacoes_tentativas.json`; o feed de avisos do INMET retornou dados.
