# Dados de 05/12/2026

`bruto/resumo.json` delimita a janela de 04/12 08h30 a 05/12 08h30 UTC (05h30 de Brasília). Cada acumulado medido termina no horário da leitura do sensor.

| Arquivo bruto | Dado conferido |
|---|---|
| `bruto/cemaden_getJson2_todas_ufs.json` | Porto Walter (AC) 74,4 mm em 24 h, sensor 18136, às 05h10 BRT. Lagoa Grande (MG) 63,8 mm, sensor 9357, às 05h30 BRT. Corguinho (MS) 43 mm, sensor 7914, às 05h20 BRT. |
| Mesmo bruto CEMADEN | Soma dos acumulados de 24 h, por UF, com uma leitura não negativa por pluviômetro tipo 1 enviado nas seis horas até o corte. 5.599,22 mm·estação em 1.061 pluviômetros. Maior soma: MG 1.666,42, seguida de AC 552,00 e GO 384,40 mm·estação. |
| `bruto/noaa_metar_brasil_24h.json` | SBCO, 04/12 às 09h UTC (06h BRT): 11 °C na Base Aérea de Canoas. |
| `bruto/inpe_focos_diario_br_20261204.csv` | 7.201 linhas no recorte diário UTC; 1.957 de GOES-19, das quais 531 no Maranhão e 896 no Pará. 0 linhas AQUA_M-T no CSV recebido. A cena agrega posições vizinhas em células de 0,05° para o mapa. |
| `bruto/inmet_avisos_ativos.json` | Geocódigos únicos por aviso: 56597 (813), 56601 (46), 56596 (2.768), 56605 (95), 56599 (144) e 56603 (1.256). Validades e fontes em `noticias.md`. |
| `bruto/openmeteo_capitais_3d.json` | O ponto de São Paulo tem 7,9 mm previstos para 05/12 e 41 mm para 06/12. São previsões de um ponto por capital. |
| `bruto/previsao7d.json` | 909,7 mm somados nas 27 capitais de 05 a 11/12. Domingo 06/12 lidera (181,5 mm somados). O Norte lidera por região (262,4 mm), seguido de SE (213,4), CO (197,0), NE (123,8) e S (113,1). Teresina chega ao pico previsto de 39,9 °C em 06/12. A linha do gráfico é a média das máximas diárias das 27 capitais. |
| `../sat/web/ir_tempos.json` | 47 quadros GOES-19 no infravermelho, de 04/12 às 05h a 05/12 às 05h BRT. Blue Marble estático reutilizado da edição de 04/12 para cobrir o entorno do recorte de satélite. |

A soma automática do CEMADEN, 18.621,5 mm·estação em 1.178 estações, inclui 12.584,0 mm de uma estação tipo 5 em Pedro Alexandre (BA). A edição usa o filtro uniforme de pluviômetros tipo 1 do modelo. Para fala e contadores inteiros, são truncados os totais dos pluviômetros (5.599) e da previsão (909). O valor observado agrega estações e o previsto agrega pontos de capitais. Ambos são somas de leituras ou pontos, sem significado de lâmina de chuva nacional.

A série horária INMET retornou HTTP 204 em 25 tentativas, conforme `bruto/inmet_estacoes_tentativas.json` e `bruto/resumo.json`. O feed de avisos veio em separado e foi usado normalmente. A coleta parcial de focos de 05/12 não entrou no vídeo.
