# Open-Meteo · leitura de 28/11/2026

Janela de domingo, 29/11, a sábado, 05/12/2026. Fonte: [Open-Meteo Forecast API](https://api.open-meteo.com/v1/forecast), coleta arquivada em `../om/prev15_resumo.json` (blocos `semana`), `../om/prev15_grade.json` e `../om/prev15_capitais.json`. A grade amostra pontos espaçados 1,5° e não representa o total ou a média de cada município ou estado. Cada intervalo diário segue o calendário da coleta (America/Sao_Paulo).

| Fala | Local ou ponto (lon, lat) | Data | Previsão |
|---|---|---|---|
| f1 | Amazonas, ao norte de Manaus (−60,0; −1,5) | 29/11 a 05/12 | 185,8 mm no acumulado, maior da grade desta rodada |
| f2 | Mesmo ponto do Amazonas | Sábado, 05/12 | 67,8 mm, maior volume diário do ponto na janela |
| f3 | Áreas de SP, MG e RJ | Domingo, 29/11, 00h00–23h59 | Aviso laranja do INMET 56526, ver `bruto/inmet_avisos_ativos.json` |
| f4 | Campo Grande (capital) | Quinta, 03/12 | 40,8 mm de chuva, maior valor diário da capital na janela |
| f5 | Interior do Piauí (−42,0; −6,0) | Sexta, 04/12 | 40,7 °C de máxima, maior da grade na janela |
| f6 | Leste de Goiás (−48,0; −16,5) | Quinta, 03/12 | 63,4 km/h de rajada, maior da grade na janela |
| f7 | Sul gaúcho (−52,5; −31,5) | Sexta, 04/12 | 11,7 °C de mínima, menor da grade na janela |

Chuva no ponto do Amazonas, em ordem (29/11 a 05/12): 20,3 + 14,6 + 6,0 + 8,7 + 44,1 + 24,3 + 67,8 = 185,8 mm. A máxima por UF no resumo é arredondada pelo coletor. Os números da fala, do quadro zero e dos painéis usam os valores com uma casa decimal do ponto ou da capital.

Referência geográfica para “ao norte de Manaus”: o ponto da grade fica ao norte da capital, na área de Presidente Figueiredo. A [lei orgânica municipal](https://cmpfg.am.gov.br/wp-content/uploads/2025/02/LEI-ORGANICA-CMPF-2024.pdf) situa o município ao norte de Manaus. O [mapa municipal do IBGE](https://geoftp.ibge.gov.br/cartas_e_mapas/mapas_municipais/colecao_de_mapas_municipais/2022/AM/presidente_figueiredo/A0_1303536_MM.pdf) dá a posição da sede, distinta do ponto previsto.
