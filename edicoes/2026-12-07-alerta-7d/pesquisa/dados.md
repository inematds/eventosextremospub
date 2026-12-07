# Dados da previsão de 8 a 14/12/2026

Rodada Open-Meteo `best_match` lida em 07/12/2026, fuso America/Sao_Paulo. Arquivos brutos da edição `om/prev15_grade.json`, `om/prev15_capitais.json` e ranking `om/prev15_resumo.json`. Só foi usada a janela de terça 8 a segunda 14. Os máximos de grade são pontuais. O mapa usa os extremos estaduais de `grade.semana.por_uf` para graduar a cor. As colunas mostram os valores pontuais do arquivo bruto. [Endpoint do Open-Meteo](https://api.open-meteo.com/v1/forecast).

| Uso | Série / lugar | Ter 08 | Qua 09 | Qui 10 | Sex 11 | Sáb 12 | Dom 13 | Seg 14 | Número do vídeo |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| f1–f2 | Grade, chuva (mm), noroeste gaúcho (lon. −54,0 e lat. −28,5) | 0,0 | 14,7 | 28,7 | 47,7 | 47,2 | 57,9 | 44,6 | 240,8 mm acumulados, 57,9 mm no domingo |
| f4 | Capital, chuva (mm), Porto Alegre | 0,1 | 11,7 | 8,4 | 18,0 | 14,3 | 56,1 | 36,4 | 56,1 mm no domingo |
| f5 | Capital, chuva (mm), Manaus | 10,0 | 3,7 | 16,7 | 7,5 | 9,3 | 15,8 | 13,0 | 76 mm acumulados, quinta é o pico |
| f6 | Grade, rajadas (km/h), interior do RJ (lon. −43,5 e lat. −22,5) | 44,3 | 32,8 | 70,2 | 49,7 | 39,2 | 36,0 | 65,9 | 70,2 km/h na quinta |
| f7 | Capital, máximas (°C), Teresina | 38,2 | 38,2 | 38,4 | 39,3 | 38,0 | 40,0 | 40,4 | 40,4 °C na segunda |
| f8 | Capital, mínimas (°C), Curitiba | 16,0 | 15,2 | 18,0 | 19,3 | 19,3 | 20,2 | 20,2 | 15,2 °C na quarta |

**f3, INMET.** Aviso laranja 56629, Tempestade, nível Perigo, válido em 09/12 das 00h00 às 23h59, publicado no feed de avisos ativos coletado em 07/12. A contagem do campo `geocodes` soma 1.064 códigos únicos, sendo 348 no PR, 295 em SC, 410 no RS e 11 em MS. O mapa usa o polígono do próprio aviso. Brutos em `pesquisa/bruto/inmet_avisos_ativos.json` e `pesquisa/bruto/resumo.json`.

O resumo de 24 horas registrou estações INMET sem dados e NOAA METAR com HTTP 502. Esses conjuntos são de observações e ficam fora da previsão publicada. Os avisos do INMET vieram de um endpoint distinto e foram coletados.
