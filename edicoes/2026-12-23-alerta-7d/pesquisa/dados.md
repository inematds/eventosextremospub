# Open-Meteo · rodada de 23/12/2026
Modelo forecast best_match. Janela de quinta, 24/12, a quarta, 30/12, inclusive. Fonte https://api.open-meteo.com/v1/forecast e arquivos brutos em `../om/`.

| Fala | Lugar e período | Valor previsto | Arquivo bruto e campo |
|---|---|---:|---|
| f1–f2 | Oeste gaúcho, ponto −57,0° lon / −30,0° lat, de quinta (24) a quarta (30) | 193,6 mm acumulados | `prev15_grade.json`, `chuva[:7]`, e `prev15_resumo.json`, `grade.semana.chuva_acumulada_top[0]` |
| f3 | Cuiabá, sexta (25), Natal | 40,1 °C de máxima | `prev15_capitais.json`, Cuiabá, `tmax` |
| f4 | Florianópolis, sábado (26) | 41,8 °C de máxima | `prev15_capitais.json`, Florianópolis, `tmax` |
| f5 | Manaus, sábado (26) | 23,5 mm de chuva | `prev15_capitais.json`, Manaus, `chuva` |
| f6 | Interior fluminense, ponto −43,5° lon / −22,5° lat, quarta (30) | 69,8 km/h de rajada | `prev15_grade.json`, `raj` |
| f7 | Sul gaúcho, ponto −54,0° lon / −31,5° lat, quarta (30) | 13,6 °C de mínima | `prev15_grade.json`, `tmin` |

O acumulado do ponto do oeste gaúcho soma 33,4 + 40,9 + 64,7 + 0,0 + 0,6 + 7,6 + 46,4 mm, na ordem de 24 a 30/12. É o maior acumulado nos pontos da grade brasileira da coleta. As colunas mostram acumulados da mesma janela em pontos do RS; o preenchimento por UF usa `grade.semana.por_uf`.

Avisos oficiais em `bruto/inmet_avisos_ativos.json`, verificáveis pelos IDs em `noticias.md`. A previsão de 3 dias nas capitais e o resumo das últimas 24 h serviram para checar a coleta. As estações do INMET devolveram HTTP 204 e ficaram fora do roteiro. A base cartográfica é a Blue Marble do acervo local.
