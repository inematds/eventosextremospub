# Previsão de 01 a 07/12/2026

Open-Meteo Forecast, seleção automática de modelos (best_match), consultado em 30/11/2026. A grade tem pontos espaçados em 1,5°. Os valores nos pinos referem-se às coordenadas amostradas. O dia segue o calendário local da coleta (America/Sao_Paulo). [API de previsão](https://api.open-meteo.com/v1/forecast)

Dados arquivados em [resumo](../om/prev15_resumo.json), [grade diária](../om/prev15_grade.json) e [capitais](../om/prev15_capitais.json). O recorte desta edição usa apenas os blocos semana. Os máximos de chuva por UF no resumo são arredondados pelo coletor e os valores exibidos vieram dos pontos e das capitais.

| Fala | Local (longitude, latitude) | Quando | Fonte e previsão |
|---|---|---|---|
| f1 | Centro-oeste de MS (−55,5; −19,5) | Ter 01 a seg 07/12 | Open-Meteo, 152,7 mm acumulados, o maior valor da grade na janela |
| f2 | Áreas de RS, SC, PR e MS | Ter 01/12, 09h07–23h59 | INMET 56552, aviso laranja de tempestade, rajadas de 60 a 100 km/h e risco de granizo |
| f3 | Mesmo ponto de MS | Dom 06/12 | Open-Meteo, 56,0 mm, maior volume diário do ponto |
| f4 | São Paulo, capital | Dom 06/12 | Open-Meteo, 60,9 mm, maior volume diário da capital |
| f5 | Oeste do Amazonas (−69,0; −4,5) | Ter 01 a seg 07/12 | Open-Meteo, 150,7 mm acumulados e pico de 31,9 mm no sáb 05/12 |
| f6 | Interior do RJ (−43,5; −22,5) | Seg 07/12 | Open-Meteo, rajada de 74,5 km/h, maior da grade na janela |
| f7 | Interior do PI (−42,0; −6,0) | Seg 07/12 | Open-Meteo, máxima de 40,3 °C, maior da grade na janela |
| f8 | Sul gaúcho (−52,5; −31,5) | Sex 04/12 | Open-Meteo, mínima de 9,5 °C, menor da grade na janela |

- MS, chuva diária de terça a segunda, em mm. 1,5 + 19,8 + 27,3 + 10,1 + 22,6 + 56,0 + 15,4 = **152,7**.
- Oeste do AM, na mesma ordem, em mm. 25,1 + 11,4 + 17,1 + 16,4 + 31,9 + 27,0 + 21,8 = **150,7**.
- A geometria, horários e faixa de rajadas do aviso 56552 constam do item em `futuro` no [instantâneo bruto do INMET](bruto/inmet_avisos_ativos.json), coletado às 14h de 30/11. [Ficha pública do aviso](https://avisos.inmet.gov.br/56552)
