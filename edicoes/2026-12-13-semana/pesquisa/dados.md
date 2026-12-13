# Open-Meteo · consulta de 13/12/2026

[Open-Meteo Forecast](https://api.open-meteo.com/v1/forecast), seleção automática `best_match`. Recorte em horário de Brasília (America/Sao_Paulo). A grade tem espaçamento de 1,5° e os valores são pontuais. A cor do estado representa a maior amostra da grade na UF dentro do período, e a altura das colunas representa o acumulado por ponto. Fonte bruta relativa à edição em cada linha.

| Fala | Janela | Dado previsto ou projetado | Dado bruto |
|---|---|---|---|
| f1 | 14 a 20/12 | Oeste do Paraná, 191,0 mm no ponto 25,5° S, 54,0° O. Maior total da grade na semana | `om/prev15_resumo.json`, `om/prev15_grade.json`. Série 43,6 / 90,3 / 2,6 / 0,0 / 5,7 / 30,0 / 18,8 mm |
| f2 | Terça 15/12 | 90,3 mm previstos no mesmo ponto | `om/prev15_grade.json`, segundo dia da série acima |
| f3 | 13/12 21h a 14/12 9h | Aviso INMET vermelho de tempestade, 145 municípios do RS | `pesquisa/bruto/resumo.json`, aviso 56696 e JSON oficial `pesquisa/bruto/inmet_avisos_ativos.json` |
| f4 | 14 a 20/12 | Belo Horizonte, 79,5 mm. Potencial avanço das chuvas entre 15 e 16/12 pelo INMET | `om/prev15_capitais.json`, 6,7 / 4,1 / 12,5 / 16,4 / 15,9 / 8,7 / 15,2 mm. Boletim INMET de 11/12 em `noticias.md` |
| f5 | 14 a 20/12 | Oeste do Amazonas, 86,9 mm no ponto 1,5° S, 69,0° O. Pico de 23,5 mm na quarta 16/12 | `om/prev15_grade.json`, 7,1 / 10,3 / 23,5 / 10,4 / 14,5 / 14,3 / 6,8 mm |
| f6 | Quarta 16/12 | Máxima de 41,1 °C no ponto 10,5° S, 42,0° O, norte da Bahia | `om/prev15_grade.json`, campo `tmax` |
| f7 | Quinta 17/12 | Mínima de 11,4 °C no ponto 28,5° S, 49,5° O, região da serra catarinense | `om/prev15_grade.json`, campo `tmin` |
| f8 | Quinta 17/12 | Rajada de 72,7 km/h no ponto 16,5° S, 45,0° O, norte de Minas | `om/prev15_grade.json`, campo `raj` |
| f9–f10 | 21 a 28/12, dias 8 a 15 | Goiás, tendência de 149,2 mm no ponto 15,0° S, 48,0° O, com maior incerteza | `om/prev15_resumo.json`, `grade.tendencia_8a15.chuva_acumulada_top`. Série bruta 18,6 / 49,2 / 6,0 / 19,2 / 7,8 / 35,6 / 12,75 / 0,1 mm, soma 149,25 mm e exibição de 149,2 mm |

Base geográfica estática Blue Marble da NASA GIBS, arquivo `sat/web/mundo.jpg` reaproveitado da edição de 06/12. [NASA GIBS](https://www.earthdata.nasa.gov/data/tools/gibs).

O ponto de rajada no norte de Minas fica na vizinhança de Ponto Chique. Referências geográficas: [mapa municipal do IBGE](https://geoftp.ibge.gov.br/cartas_e_mapas/mapas_municipais/colecao_de_mapas_municipais/2022/MG/ponto_chique/A0_3152131_MM.pdf) e [recorte regional do Governo de Minas](https://www.mg.gov.br/sites/default/files/paginas/imagens/minasconsciente/anexo_vi_-_agrupamentos_0.pdf#page=7).
