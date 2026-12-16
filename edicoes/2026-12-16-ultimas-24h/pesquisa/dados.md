# Dados auditáveis · 16/12/2026

Coleta às 05h30 de Brasília (08h30 UTC). [Resumo e carimbo](bruto/resumo.json)

## Chuva medida · CEMADEN

| Local | Leitura (Brasília) | Estação | Acumulado móvel de 24 h |
|---|---|---|---:|
| Ji-Paraná (RO) | 16/12 às 05h10 | 17355 · G2-110012201A | 126,6 mm |
| Entre-Ijuís (RS) | 16/12 às 05h10 | 7334 · G2-Esquina Gaúcho | 42,8 mm |

O painel soma os acumulados de 24 h por identificador de estação, incluindo leituras nas seis horas até o corte. São 1.286 pluviômetros e 9.996,72 mm·estação, **soma dos pluviômetros**. As maiores somas por UF são SP (3.206,55), PR (1.462,58) e MG (1.402,36) em mm·estação. O ranking exibe a parte inteira. O resumo bruto inclui leituras posteriores ao corte e soma 10.418,6 mm·estação. As leituras são janelas móveis por estação. A cobertura da soma depende dos pluviômetros incluídos. [Registros brutos](bruto/cemaden_getJson2_todas_ufs.json)

## Avisos INMET

| ID | Tipo e grau | Vigência em Brasília | Municípios únicos |
|---|---|---|---:|
| 56716 | Tempestade, amarelo | 16/12 00h a 23h59 | 2.121 |
| 56723 | Tempestade, laranja | 16/12 00h a 23h59 · áreas de GO, MG, MS, MT, PR e SP | 215 |
| 56722 | Tempestade, laranja | 16/12 12h a 23h59 · áreas de ES, GO, MG, MS, PR, RJ e SP | 1.172 |
| 56700 | Onda de calor, vermelho | 09/12 10h55 a 16/12 23h59 · áreas de BA, GO, MG, PI e TO | 147 |
| 56715 | Baixa umidade, amarelo | 15/12 10h a 16/12 22h · áreas de AL, BA, CE, PB, PE, PI, RN e SE | 510 |
| 56718 | Tempestade, amarelo | 17/12 00h a 23h59 | 2.477 |

Vigências, geometrias e contagens derivadas dos geocódigos. Os avisos podem compartilhar municípios. [Feed INMET](bruto/inmet_avisos_ativos.json)

## Queimadas e satélite

- **INPE Queimadas.** O GOES-19 registrou 1.575 detecções de calor no Maranhão e 4.172 no Brasil no dia 15/12 UTC. Os pontos do mapa são agrupados espacialmente para legibilidade. O arquivo de 16/12 é parcial. [CSV de 15/12](bruto/inpe_focos_diario_br_20261215.csv)
- **NASA GIBS / GOES-19.** 48 quadros IR de 15/12 às 05h a 16/12 às 04h30 BRT, espaçados em 30 min. A base regional geocolor (−76, −35, −33, 7) tem Blue Marble como fundo cartográfico. [Horários dos quadros](../sat/web/ir_tempos.json)

## Previsão Open-Meteo · 16 a 22/12

A chuva é somada nos 27 pontos das capitais. A linha térmica usa a média das máximas diárias desses pontos.

| Dia | N | NE | CO | SE | S | Soma (mm) | Máxima média (°C) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qua 16 | 10,2 | 13,4 | 22,8 | 25,8 | 20,2 | 92,4 | 31,2 |
| Qui 17 | 23,6 | 31,8 | 22,0 | 48,3 | 2,2 | 127,9 | 30,9 |
| Sex 18 | 51,7 | 38,5 | 29,3 | 10,3 | 12,0 | 141,8 | 30,6 |
| Sáb 19 | 37,1 | 43,9 | 14,5 | 18,7 | 34,0 | 148,2 | 31,0 |
| Dom 20 | 27,1 | 32,2 | 11,6 | 11,3 | 22,6 | 104,8 | 31,1 |
| Seg 21 | 51,8 | 21,6 | 9,6 | 2,5 | 12,9 | 98,4 | 31,5 |
| Ter 22 | 49,0 | 26,0 | 1,8 | 10,2 | 21,0 | 108,0 | 32,0 |

Total previsto de 821,5 mm. Sábado (19) concentra o pico diário, 148,2 mm. Norte lidera as somas regionais com 250,5 mm. O ponto de Teresina tem a maior máxima prevista, 39,8 °C hoje. Na capital do Rio, previsão de 7 mm em 16/12 e 28,6 mm em 17/12. [Séries e totais](bruto/previsao7d.json) · [Dados por capital](bruto/openmeteo_capitais_3d.json)

## Limites da coleta

- Estações horárias INMET devolveram 25 respostas HTTP 204. Chuva medida pelo CEMADEN e avisos pelo feed INMET disponível. [Tentativas](bruto/inmet_estacoes_tentativas.json)
- NOAA METAR respondeu HTTP 502. A pauta usa os avisos do INMET para risco de tempestade. [Falhas da coleta](bruto/resumo.json)
