# Dados auditáveis · 18/12/2026

Corte às 05h30 de Brasília (08h30 UTC). [Carimbo e coleta](bruto/resumo.json)

## Chuva medida · CEMADEN

| Local | Leitura (BRT) | Estação | Acumulado móvel de 24 h |
|---|---|---|---:|
| Conselheiro Pena (MG) | 18/12 às 05h10 | 19335 · G2-311840302A | 103,8 mm |
| Aparecida de Goiânia (GO) | 18/12 às 04h50 | 6764 · Prédio Administrativo da Prefeitura | 79,6 mm |
| Candeias do Jamari (RO), apoio | 18/12 às 05h30 | 17347 · G2-110080902A | 52,4 mm |

O painel soma os acumulados móveis de 24 h por identificador de estação, com leitura nas seis horas anteriores ao corte. São **1.633 pluviômetros e 14.886,56 mm·estação**, soma dos pluviômetros. As maiores somas por UF são MG (6.925,80), RJ (2.569,97) e ES (1.365,89), em mm·estação. O ranking usa a parte inteira. As leituras têm horários e cobertura próprios. O resumo sem esse filtro de corte soma 15.827,7 mm·estação em 1.730 estações. [Estações brutas](bruto/cemaden_getJson2_todas_ufs.json)

## Avisos INMET

| ID | Tipo e grau | Vigência em Brasília | Municípios únicos |
|---|---|---|---:|
| 56744 | Chuvas intensas · amarelo | 18/12 00h–23h59 | 377 |
| 56748 | Tempestade · amarelo | 18/12 00h–23h59 | 1.940 |
| 56749 | Tempestade · amarelo | 18/12 12h–23h59 | 760 |
| 56741 | Tempestade · laranja | 18/12 00h–23h59 · MG, ES, SP, GO, RJ e DF | 900 |
| 56743 | Onda de calor · vermelho | 09/12 10h55 a 18/12 23h59 · BA, TO, PI, MG e GO | 147 |
| 56742 | Tempestade · amarelo | 19/12 00h–23h59 | 3.372 |

As contagens são de geocódigos distintos por aviso. Pode haver sobreposição entre avisos. A cena mostra os polígonos de 56741, 56743 e 56742. [Feed coletado](bruto/inmet_avisos_ativos.json)

## Calor, focos e satélite

- **NOAA METAR.** O aeroporto de Petrolina (SBPL) marcou 39 °C em 17/12 às 16h BRT, reporte de 19h UTC com grupo de temperatura `39/15`. O resumo cobre 2.137 observações de 108 aeroportos. [Leituras brutas](bruto/noaa_metar_brasil_24h.json)
- **INPE Queimadas.** No dia 17/12 UTC, o GOES-19 registrou 1.027 detecções de calor no Pará e 2.243 no Brasil. São detecções de um mesmo satélite e dia UTC; o mapa agrupa pontos próximos. O CSV de 18/12 era parcial. [CSV de 17/12](bruto/inpe_focos_diario_br_20261217.csv)
- **NASA GIBS / GOES-19.** A sequência tem 44 quadros infravermelhos de 17/12 às 05h a 18/12 às 05h BRT. Há uma lacuna em 17/12, entre 09h30 e 12h30. A composição usa a imagem geocolor regional e a base cartográfica Blue Marble da edição anterior. [Horários UTC dos quadros](../sat/web/ir_tempos.json)

## Previsão Open-Meteo · 18 a 24/12

Cada barra soma a chuva prevista nos pontos das 27 capitais. A linha mostra a média das temperaturas máximas diárias nesses pontos, em escala própria. Todos os dias são previstos.

| Dia | N | NE | CO | SE | S | Soma (mm) | Máxima média (°C) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sex 18 | 41,1 | 26,3 | 7,2 | 22,7 | 6,7 | 104,0 | 30,5 |
| Sáb 19 | 20,6 | 34,2 | 26,0 | 23,2 | 50,5 | 154,5 | 31,2 |
| Dom 20 | 26,1 | 27,7 | 12,2 | 10,0 | 19,9 | 95,9 | 31,3 |
| Seg 21 | 45,6 | 21,6 | 0,9 | 1,1 | 4,4 | 73,6 | 31,6 |
| Ter 22 | 27,5 | 22,7 | 3,0 | 1,8 | 11,2 | 66,2 | 32,2 |
| Qua 23 | 48,6 | 25,8 | 4,7 | 1,5 | 49,2 | 129,8 | 32,4 |
| Qui 24 | 23,0 | 24,4 | 5,4 | 1,2 | 7,8 | 61,8 | 32,5 |

A soma de sete dias é **685,8 mm** nos pontos das capitais. Sábado lidera a chuva somada (154,5 mm) e o Norte tem a maior soma regional no período (232,5 mm). O maior pico de temperatura previsto é em Teresina, com 39 °C na sexta (18/12). Os dois totais mostrados em sequência têm coberturas e unidades diferentes. [Séries agregadas](bruto/previsao7d.json) · [Previsão por capital](bruto/openmeteo_capitais_3d.json)

## Limites da coleta

- O endpoint horário de estações do INMET devolveu 25 respostas HTTP 204. O observado está sustentado por CEMADEN e NOAA; os avisos do INMET vieram pelo feed. [Tentativas](bruto/inmet_estacoes_tentativas.json)
