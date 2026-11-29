# Dados · 29/11/2026

Corte da coleta em `bruto/resumo.json`: 28/11 08h30 UTC a 29/11 08h30 UTC, ou 05h30 em Brasília. O acumulado de cada pluviômetro se refere às 24 horas anteriores à sua última leitura.

| Fonte e bruto | Dado conferido | Janela ou unidade |
|---|---|---|
| CEMADEN · `bruto/cemaden_getJson2_todas_ufs.json` | Campestre (MG) **111,8 mm**, sensor 19298 (G2-311100203A); Rochedo (MS) **88,8 mm**, sensor 7926 (Centro) | 24 h até 05h10 e 05h00 BRT, respectivamente, em 29/11 |
| CEMADEN · mesmo bruto | Juiz de Fora (MG) **108,59 mm**, sensor 3597; Tambaú (SP) **96,8 mm**, sensor 19848; Miguel Pereira (RJ) **86,6 mm**, sensor 18796; Sulina (PR) **29,8 mm**, sensor 19108 | Contexto instrumental, sem narração. 24 h até 05h10 BRT em 29/11 |
| CEMADEN · mesmo bruto | **14.751,45 mm·estação** somados em **1.324 pluviômetros**. SP 5.515,94, MG 4.014,73, RJ 2.366,67 mm·estação | Soma de `acc24hr` não negativo por UF, um registro por sensor tipo 1, leitura após 02h30 e até 08h30 UTC. Narração, contador e ranking truncam para inteiros |
| INPE Queimadas · `bruto/inpe_focos_diario_br_20261128.csv` | **359 focos no Pará** e **677 no Brasil**, satélite de referência AQUA_M-T | Dia 28/11 UTC. Focos são detecções. Coordenadas próximas compartilham marcador. Arquivo parcial de 29/11 ficou fora |
| NOAA · `bruto/noaa_metar_brasil_24h.json`, `bruto/resumo.json` | **38 °C** no aeroporto de Teresina (SBTE); **37 °C** em Itaituba (SBIH); **14 °C** no Bacacheri, Curitiba (SBBI) | 28/11, 16h00, 14h00 e 07h00 BRT, respectivamente. Só Teresina entra no vídeo |
| INMET · `bruto/inmet_avisos_ativos.json` | Laranja 56526: **499** municípios (SP 272, MG 188 e RJ 39); chuvas intensas amarelo 56532: **1.347**; baixa umidade amarelo 56533: **589**; tempestade amarelo 56527: **1.555** | Avisos vigentes ou já emitidos no corte, ver horários em noticias.md. O laranja prevê de 50 a 100 mm/dia nas áreas cobertas, com risco de alagamento, deslizamento ou transbordamento |
| Open-Meteo · `bruto/openmeteo_capitais_3d.json` | Rio de Janeiro: **16,7 mm previstos domingo**. Porto Velho: **14,2 mm previstos segunda** | Chuva diária para os pontos das capitais. Constam na tela dos avisos |
| Open-Meteo · `bruto/previsao7d.json` | **892,2 mm** somados nas 27 capitais, 29/11–05/12. Sábado 05/12 tem a maior soma diária (**175,0 mm**). O Norte soma **334,4 mm**. Teresina tem a maior máxima prevista da série (**39,6 °C**, terça, 01/12) | A linha vermelha é a média diária das máximas nas capitais. Total exibido: 892 mm. Regiões: N 334,4; NE 145,3; CO 191,3; SE 155,1; S 66,1 mm. Modelo best_match |
| NASA GIBS / NOAA GOES-19 · `../sat/web/ir_tempos.json` | **49 quadros** IR, intervalo de 30 min; geocolor GOES-19; Blue Marble estático da edição anterior | 28/11 às 05h00 a 29/11 às 05h00 BRT. A borda dos recortes recebe transição de opacidade |

O total automático CEMADEN de 26.754,2 mm·estação inclui vários tipos de estação, com leituras de tipo 5 de 9.307,0 mm em Pedro Alexandre e 1.237,0 mm em Aquidabã. O total editorial foi recalculado a partir dos pluviômetros de tipo 1 com recência de até seis horas. Ele soma medições de estações. A previsão soma pontos das capitais. As duas métricas não representam lâmina sobre uma área nem são diretamente comparáveis.

Falha registrada em `bruto/resumo.json`: 25 respostas HTTP 204 nas consultas de estações horárias do INMET. A edição usa os pluviômetros do CEMADEN, METAR da NOAA e o conjunto disponível de avisos do INMET.
