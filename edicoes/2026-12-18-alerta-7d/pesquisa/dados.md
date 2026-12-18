# Previsão de 19 a 25/12/2026

Fonte dos números: Open-Meteo Forecast (`best_match`), leitura de 18/12/2026. Janela `semana` em `../om/prev15_resumo.json`; séries dos pontos em `../om/prev15_grade.json`; comparação com capitais em `../om/prev15_capitais.json`. A grade de 1,5° amostra pontos; os valores não representam a totalidade de um município ou estado.

| Ameaça | Ponto [lon, lat] | Valor e dia |
|---|---|---|
| Chuva no sul do Rio Grande do Sul | [-54, -31,5] | **186,5 mm** de sábado (19) a sexta de Natal (25), máximo semanal da grade. Série diária (mm): 3,3; 4,2; 0,0; 11,5; 36,1; **71,4** na quinta (24); **60,0** na sexta (25). |
| Chuva no norte do Amapá | [-51, 3] | **119,3 mm** de sábado (19) a sexta (25). Série diária (mm): 16,1; 5,3; 21,7; 19,3; **21,9** na quarta (23); 15,6; 19,4. |
| Calor no norte de Minas Gerais | [-43,5, -15] | Máxima de **41,2 °C** na quinta (24), maior da grade. |
| Rajada no oeste gaúcho | [-57, -30] | Rajada máxima de **68,4 km/h** na quinta (24), maior da grade. |
| Mínima no centro de Minas Gerais | [-43,5, -19,5] | Mínima de **15,2 °C** na sexta (25), menor da grade. |

As cores por UF vêm de `grade.semana.por_uf`. Colunas e contadores preservam a precisão das séries brutas. A chuva somada de um ponto não é extrapolada para uma região inteira.

Base geográfica do vídeo: NASA Blue Marble, cópia local de `../2026-12-13-semana/sat/web/mundo.jpg` para `sat/web/mundo.jpg`. Avisos sobrepostos a partir do feed oficial `https://apiprevmet3.inmet.gov.br/avisos/ativos`.

Uma consulta horária pontual de conferência (`bruto/openmeteo-minima-centro-mg-25dez.json`) trouxe 16,2 °C às 03h00 de 25/12, diferente dos 15,2 °C da série diária da rodada. A edição mantém a previsão diária da coleta comum a todo o país e não atribui horário à mínima.
