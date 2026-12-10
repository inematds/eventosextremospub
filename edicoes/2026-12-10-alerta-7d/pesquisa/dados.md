# Open-Meteo · rodada coletada em 10/12/2026

A previsão brasileira cobre sexta, 11/12, a quinta, 17/12. O resumo da grade de 1,5° está em `../om/prev15_resumo.json`, caminho `grade.semana`. As séries diárias vêm de `../om/prev15_grade.json` (`pts`, coordenadas em ordem longitude, latitude). Os valores abaixo são pontuais, conforme a previsão `best_match` da [API Open-Meteo](https://api.open-meteo.com/v1/forecast), e podem mudar em novas rodadas.

| Quando | Lugar e ponto (lon, lat) | Variável | Previsão exata |
|---|---|---|---|
| Dom 13/12 | Noroeste do RS, região de Ijuí (-54, -28,5) | Chuva diária | 132,6 mm, maior diária da grade nacional no período |
| Sex 11/12 a qui 17/12 | Mesmo ponto (-54, -28,5) | Chuva acumulada | 235,5 mm, maior acumulado pontual da grade nacional |
| Dom 13/12 | Norte do RS (-52,5, -28,5) | Rajada máxima | 71,3 km/h |
| Ter 15/12 | Sul de MS (-55,5, -22,5) | Chuva diária | 77,5 mm |
| Seg 14/12 | Leste do AP (-51, 3) | Chuva diária | 43,0 mm |
| Qui 17/12 | Interior do PI (-42, -6) | Temperatura máxima | 41,7 °C |
| Qui 17/12 | Meio-Oeste de SC (-51, -27) | Temperatura mínima | 12,9 °C |

Chuva diária prevista no ponto destacado do RS, em mm:

| Sex 11 | Sáb 12 | Dom 13 | Seg 14 | Ter 15 | Qua 16 | Qui 17 | Soma |
|---|---|---|---|---|---|---|---|
| 40,7 | 22,8 | 132,6 | 38,4 | 1,0 | 0,0 | 0,0 | 235,5 |

Os 132,6 mm de domingo correspondem a mais da metade de 235,5 mm no mesmo ponto. O pino “Região de Ijuí” usa a coordenada da previsão. A sede municipal, na região noroeste, tem posição própria no [mapa municipal do IBGE](https://geoftp.ibge.gov.br/cartas_e_mapas/mapas_para_fins_de_levantamentos_estatisticos/contagem_da_populacao_e_censo_agropecuario_2007/mapas_municipais_estatisticos/rs/ijui.pdf). A coleta de capitais em `../om/prev15_capitais.json` foi usada como referência de cobertura nacional. Os avisos e seus valores constam em [noticias.md](noticias.md).
