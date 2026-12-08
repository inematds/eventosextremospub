# Previsão de 09 a 15/12/2026

Leitura de 08/12/2026. [Open-Meteo, endpoint forecast](https://api.open-meteo.com/v1/forecast), seleção `best_match`. Os valores são previsões pontuais por dia no horário local usado pelo coletor (`America/Sao_Paulo`). A grade amostral é de 1,5°. Coordenadas em longitude, latitude. As fontes locais se referem à raiz da edição.

| Fala | Dia | Medida prevista | Recorte | Bruto e campo |
|---|---|---|---|---|
| f1 | qua 09/12 | 61,7 mm no dia | Oeste do PR, −54,0; −25,5 | `om/prev15_grade.json`, `pts[].chuva[0]`; maior chuva diária da grade no dia |
| f3 | sex 11/12 | 65,5 mm no dia | Oeste de SC, −52,5; −27,0 | `om/prev15_grade.json`, `pts[].chuva[2]` |
| f4 | seg 14/12 | 83,4 mm no dia | Noroeste do RS, −54,0; −28,5 | `om/prev15_grade.json`, `pts[].chuva[5]`; maior dia no ponto e na grade nacional nesta janela |
| f5 | seg 14/12 | 53,4 mm no dia | Norte do AP, −51,0; 3,0 | `om/prev15_grade.json`, `pts[].chuva[5]` |
| f6 | seg 14/12 | 68,8 km/h de rajada | Leste do MS, −52,5; −21,0 | `om/prev15_grade.json`, `pts[].raj[5]`; maior rajada da grade na janela |
| f7 | seg 14/12 | 42,1 °C de máxima | Interior do PI, −42,0; −6,0 | `om/prev15_grade.json`, `pts[].tmax[5]`; maior máxima da grade na janela |
| f8 | ter 15/12 | 13,7 °C de mínima | Serra gaúcha, −51,0; −28,5 | `om/prev15_grade.json`, `pts[].tmin[6]`; menor mínima da grade na janela |

A série de chuva do ponto no oeste do PR é 61,7 / 25,0 / 45,7 / 8,4 / 16,5 / 20,8 / 23,0 mm de quarta a terça. `om/prev15_resumo.json` → `grade.semana` fundamenta as cores por UF. No mapa de chuva, as colunas mostram a distribuição de pontos amostrados no dia indicado, em altura proporcional aos milímetros. `om/prev15_capitais.json` foi conferido para decidir entre capitais e pontos mais expostos.

Para f2, consultar os avisos e as contagens de quarta e quinta em [noticias.md](noticias.md).
