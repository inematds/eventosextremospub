# Dados da edição de 04/12/2026

Janela inclusiva de sábado 05/12 a sexta-feira 11/12. Open-Meteo best_match, previsão coletada em 04/12/2026. Resumo em [prev15_resumo.json](../om/prev15_resumo.json), chave `grade.semana`. Séries em [prev15_grade.json](../om/prev15_grade.json), chave `pts`. A grade tem passo de 1,5°. As séries abaixo representam pontos da previsão. O dia é o da série diária do coletor.

| Fala | Local e coordenadas (lon, lat) | Medida prevista e data | Série diária de 05 a 11/12 na unidade citada |
|---|---|---|---|
| f3 | Interior de SP (−49,5; −22,5) | 69 mm no sábado 05/12 | 69; 21,7; 15,8; 10,5; 8,8; 19,7; 18,6 |
| f4 | Sul de MG (−46,5; −22,5) | 184,4 mm de 05 a 11/12, pico de 64,1 mm no domingo 06/12 | 33,2; 64,1; 42,4; 5,4; 4,1; 23,4; 11,8 |
| f5 | Norte do AP (−51; 3) | 155,5 mm de 05 a 11/12, pico de 31,2 mm na segunda 07/12 | 22,3; 15,9; 31,2; 20,2; 25,2; 23,5; 17,2 |
| f6 | Interior do RJ (−43,5; −22,5) | Rajada de 78,1 km/h na segunda 07/12 | 27; 71,6; 78,1; 48,2; 27,7; 68,4; 61,9 |
| f7 | Interior do PI (−42; −6) | Máxima de 41,5 °C na terça 08/12 | 38,7; 40,6; 40,1; 41,5; 40,3; 39,5; 39,8 |
| f8 | Rio Pardo, RS (−52,5; −30) | Mínima de 12,9 °C no sábado 05/12 | 12,9; 19,3; 20,2; 17,9; 17,4; 19,1; 18,6 |

A camada por estado usa `grade.semana.por_uf` para as métricas do Open-Meteo. O máximo acumulado de chuva por UF nessa chave é arredondado pelo coletor. Os valores exibidos de chuva vêm da série pontual, com a precisão do dado bruto. A série das capitais em [prev15_capitais.json](../om/prev15_capitais.json) também foi conferida. Na capital paulista a previsão é de 4 mm no sábado, distinta dos 69 mm no ponto do interior.

O ponto gaúcho cai no município de Rio Pardo (geocódigo 4315701), conferido na malha `geo/mun43.json` do projeto.

Os números do INMET são contagens de geocódigos únicos por aviso. O relatório de cobertura e as datas estão em [noticias.md](noticias.md). A data de edição do quadro zero é sexta-feira, 04/12/2026.
