# Open-Meteo · previsão de 22 a 28/12/2026

Consulta em 21/12/2026. Fonte: [Open-Meteo Forecast](https://api.open-meteo.com/v1/forecast), seleção automática `best_match`. Arquivos brutos da edição: `../om/prev15_grade.json`, `../om/prev15_capitais.json` e recorte `grade.semana` em `../om/prev15_resumo.json`. Valores da grade de 1,5° por ponto, sem extrapolação a municípios inteiros. Coordenadas em longitude, latitude.

| Ponto | Medida | Ter 22 | Qua 23 | Qui 24 | Sex 25 | Sáb 26 | Dom 27 | Seg 28 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Sul do RS (-54, -31,5) | Chuva, mm | 13,9 | 18,4 | 62,4 | 35,3 | 49,0 | 0 | 5,4 |
| Ao norte de Manaus, AM (-61,5, -1,5) | Chuva, mm | 5,6 | 18,7 | 13,7 | 29,7 | 11,4 | 7,2 | 13,8 |
| Sul de GO (-49,5, -18) | Máxima, °C | 36,5 | 37,4 | 38,5 | 40,6 | 41,2 | 41,2 | 42,5 |
| Oeste do RN (-37,5, -6) | Rajada máxima, km/h | 46,1 | 69,5 | 48,6 | 49,0 | 47,2 | 49,7 | 44,6 |
| Centro de MG (-43,5, -19,5) | Mínima, °C | 16,3 | 16,6 | 15,6 | 15,6 | 16,3 | 16,7 | 15,9 |

- Sul do RS: acumulado previsto de 184,4 mm de terça (22) a segunda (28), líder na grade. Pico no ponto na quinta (24), com 62,4 mm.
- AM: acumulado previsto de 100,1 mm no mesmo período, máximo do estado entre os pontos da amostra. Pico na sexta (25), com 29,7 mm.
- GO: 42,5 °C na segunda (28), maior máxima da grade no período.
- RN: 69,5 km/h na quarta (23), maior rajada da grade no período.
- MG: 15,6 °C na quinta (24), mínima mais baixa na grade, repetida na sexta (25).
- Base geográfica: Blue Marble reaproveitada do boletim de 20/12. Os preenchimentos da abertura mostram o polígono do INMET. Os preenchimentos de previsão por UF usam `grade.semana.por_uf`.
