# Previsão de 6 a 12 de dezembro de 2026

Open-Meteo Forecast, seleção padrão `best_match`, leitura de 05/12/2026. A janela vai de domingo 06/12 a sábado 12/12 no fuso da coleta (America/Sao_Paulo). Os acumulados são por ponto, calculados com as sete parcelas diárias. A grade tem passo de 1,5° e o destaque por estado usa `grade.semana.por_uf`; o valor arredondado desse resumo estadual serve apenas ao mapa. [Fonte Open-Meteo](https://api.open-meteo.com/v1/forecast)

| Fala | Ponto e arquivo bruto | Valores previstos e datas |
|---|---|---|
| f1 | Oeste do PR, lon −54°, lat −25,5°, `om/prev15_grade.json`; liderança em `om/prev15_resumo.json → grade.semana.chuva_acumulada_top` | 162,8 mm de 06 a 12/12. Por dia: 12,8 + 0,4 + 6,9 + 19,2 + 20,4 + 39,3 + 63,8 mm. Pico pontual no sábado 12/12. |
| f2 | `pesquisa/bruto/inmet_avisos_ativos.json → futuro`, registro 56603 | INMET, perigo (laranja), tempestade de 00h01 a 23h59 de domingo 06/12. São 1.256 códigos municipais únicos em PR, SC, SP, MG, MS e RJ. O aviso cita granizo e queda de árvores. Consulta de 05/12. |
| f3 | Sul de MG, lon −46,5°, lat −22,5°, `om/prev15_grade.json` | 151,6 mm de 06 a 12/12. Por dia: 49,4 + 33,4 + 6,9 + 8,3 + 20,8 + 18,2 + 14,6 mm. Pico no domingo 06/12. |
| f4 | Leste de MS, lon −52,5°, lat −21°, `om/prev15_grade.json` | 38,2 mm no domingo 06/12, maior valor estadual daquele dia entre os pontos da grade. |
| f5 | Manaus, `om/prev15_capitais.json → capitais` | 89,3 mm de 06 a 12/12: 22,4 + 19,8 + 16,5 + 9,6 + 7,2 + 10,8 + 3,0 mm. Pico no domingo 06/12. |
| f6 | Interior fluminense, lon −43,5°, lat −22,5°, `om/prev15_grade.json` | 74,5 km/h de rajada prevista na segunda 07/12. |
| f7 | Interior da BA, lon −42°, lat −10,5°, `om/prev15_grade.json` | 40,5 °C de máxima prevista na quarta 09/12. |
| f8 | Curitiba, `om/prev15_capitais.json → capitais` | 14,1 °C de mínima prevista no domingo 06/12. |

Aviso de tempestade: [painel do INMET](https://alertas2.inmet.gov.br/) e [feed oficial preservado no bruto](https://apiprevmet3.inmet.gov.br/avisos/ativos). Data da edição: 05/12/2026. A janela de sete dias começa amanhã.
