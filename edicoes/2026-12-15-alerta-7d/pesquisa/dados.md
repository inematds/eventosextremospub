# Dados da edição · 15/12/2026

Janela de quarta, 16/12, a terça, 22/12. Modelo Open-Meteo `best_match`, lido em 15/12. A grade tem espaçamento de 1,5°. Resultados pontuais variam dentro de cada estado.

| Fala | Previsão exata | Dia ou intervalo | Arquivo bruto e chave |
|---|---|---|---|
| f1 | 120,1 mm, maior acumulado entre os pontos brasileiros da grade, sul de SP, −48°, −24° | 16 a 22/12. 29,0 + 62,4 + 3,9 + 10,2 + 4,6 + 4,4 + 5,6 mm | `om/prev15_resumo.json`, `grade.semana.chuva_acumulada_top[0]`. Série em `om/prev15_grade.json` |
| f2 | 62,4 mm nesse mesmo ponto, maior valor diário da série local | quinta, 17/12 | `om/prev15_grade.json`, campo `chuva`, índice 1 |
| f3 | 63,8 mm em Curitiba | quarta, 16/12 | `om/prev15_capitais.json`, Curitiba, `chuva[0]` |
| f5 | 102,4 mm, sudeste do Amazonas, −58,5°, −6°. Pico local de 28,3 mm | 16 a 22/12. 4,7 + 28,3 + 17,2 + 12,0 + 3,6 + 20,4 + 16,2 mm. Pico quinta, 17/12 | `om/prev15_grade.json`, campo `chuva`. Acumulado em `om/prev15_resumo.json`, `grade.semana.chuva_acumulada_top` |
| f6 | Máxima de 41,1 °C, oeste da BA, −43,5°, −13,5°, topo da grade no período | sábado, 19/12 | `om/prev15_grade.json`, `tmax[3]`. `grade.semana.calor_top` |
| f7 | Rajada de 60,5 km/h, oeste do RN, −37,5°, −6°, topo da grade no período | segunda, 21/12 | `om/prev15_grade.json`, `raj[5]`. `grade.semana.rajada_top` |
| f8 | Mínima de 14,0 °C, Meio-Oeste de SC, −51°, −27°, menor mínima da grade no período | quinta, 17/12 | `om/prev15_grade.json`, `tmin[1]`. `grade.semana.frio_top` |

Os preenchimentos dos estados são calculados com `grade.semana.por_uf` de `om/prev15_resumo.json`. `chuva_max` resume o maior acumulado de um ponto de cada UF, em milímetros inteiros. Os contadores usam as séries diárias com decimais.

`pesquisa/bruto/resumo.json` e `pesquisa/bruto/inmet_avisos_ativos.json` foram coletados a partir de 17h00 UTC de 15/12. Os avisos públicos com data dentro da janela estão detalhados em [noticias.md](noticias.md). A previsão de capitais de 3 dias foi conferida como referência operacional; para os números do vídeo, foi usada uma só coleta do Open-Meteo.
