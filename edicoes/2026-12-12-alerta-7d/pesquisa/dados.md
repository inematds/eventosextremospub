# Previsões Open-Meteo lidas em 12/12/2026

Janela diária, em horário de Brasília, de domingo 13 a sábado 19/12. Consulta sem chave [Open-Meteo Forecast API](https://api.open-meteo.com/v1/forecast) pelo coletor `coleta/previsao15d.py`. Os valores são previsões pontuais e podem mudar. A grade tem resolução de 1,5°. As capitais foram revisadas no resumo, e os extremos selecionados vieram da grade.

| Fala | Ponto da grade (lon, lat) | Número, unidade e dia | Arquivo e campo |
|---|---|---|---|
| f4 | Centro-sul do PR (−52,5; −25,5) | **136,9 mm** de dom 13 a sáb 19/12, maior acumulado da grade. Série diária em mm: 28,8; 11,3; **63,7**; 33,1; 0; 0; 0. Pico do ponto na ter 15/12. | `../om/prev15_grade.json`, `chuva`; `../om/prev15_resumo.json`, `grade.semana.chuva_acumulada_top`. |
| f5 | Interior do PI (−42; −6) | Máxima **40,8 °C** ter 15/12. Empata com ponto da BA, que chega à mesma máxima qua 16/12. O aviso vermelho do INMET citado antes vai até seg 14/12. | Grade `tmax`; resumo `grade.semana.calor_top`. |
| f6 | Leste do AP (−51; 3) | **29,9 mm** seg 14/12, pico diário no ponto. | Grade `chuva`. |
| f7 | Treviso, na encosta da Serra Geral (−49,5; −28,5) | Mínima **12 °C** qui 17/12, menor da grade na janela. | Grade `tmin`; resumo `grade.semana.frio_top`. |
| f8 | Oeste do RS (−55,5; −28,5) | Rajada **73,8 km/h** sáb 19/12, maior rajada da grade na janela. | Grade `raj`; resumo `grade.semana.rajada_top`. |

A capa usa a previsão de curto prazo da Defesa Civil RS para o domingo, registrada em `noticias.md`. Ela se refere a chuvas localizadas em 12 horas. A previsão do Paraná usa sete totais diários do Open-Meteo em um ponto indicado no mapa.

O ponto de SC foi localizado no município de Treviso pela malha municipal local `geo/mun42.json`. A [lei de criação do município](https://leis.alesc.sc.gov.br/ato-normativo/11352) descreve seus limites na Serra Geral.
