# Dados auditáveis · 17/12/2026

Corte às 05h30 de Brasília (08h30 UTC). A coleta dos pluviômetros começou nesse horário e recebeu leituras posteriores, que foram removidas dos valores usados na edição. [Resumo da coleta e carimbo](bruto/resumo.json)

## Chuva medida · CEMADEN

| Local | Leitura (Brasília) | Estação | Acumulado móvel de 24 h |
|---|---|---|---:|
| Maragogi (AL) | 17/12 às 05h20 | 6558 · Centro | 122,07 mm |
| Porto Velho (RO) | 17/12 às 05h00 | 3151 · AC São Sebastião | 100,77 mm |
| Planaltina (GO) | 17/12 às 05h10 | 18212 · G2-521760901A | 36,6 mm |
| Cubatão (SP), apoio à pesquisa | 17/12 às 05h20 | 3646 · Parque Fernando Jorge | 112,71 mm |

O painel soma os acumulados móveis de 24 h por identificador de estação, com leitura nas seis horas anteriores ao corte. São **1.593 pluviômetros e 27.756,10 mm·estação**, soma dos pluviômetros. Os maiores totais por UF são SP (13.484,82), MG (7.175,58) e RJ (4.464,66), em mm·estação. O ranking usa a parte inteira. A cobertura varia conforme as estações incluídas. O resumo da coleta, antes do recorte, soma 29.143,0 mm·estação em 1.650 estações. Cada valor é pontual e tem a hora da última leitura. [Registros brutos](bruto/cemaden_getJson2_todas_ufs.json)

## Avisos INMET

| ID | Tipo e grau | Vigência em Brasília | Municípios únicos |
|---|---|---|---:|
| 56729 | Tempestade, amarelo | 17/12 00h01–23h59 | 2.508 |
| 56731 | Chuvas intensas, laranja | 17/12 00h01–23h59 · áreas de MG, ES e RJ | 394 |
| 56732 | Onda de calor, vermelho | 09/12 10h55 a 17/12 23h59 · áreas de BA, TO, PI, MG e GO | 147 |
| 56733 | Baixa umidade, amarelo | 17/12 10h–22h · áreas de CE, BA, PI, PE, AL, PB e SE | 341 |
| 56734 | Tempestade, amarelo | 18/12 00h01–23h59 | 3.011 |
| 56721 | Tempestade, amarelo | 19/12 00h–23h59 | 2.146 |
| 56736 | Tempestade, amarelo | 20/12 00h01–23h59 | 1.961 |

Os avisos podem compartilhar municípios. As contagens são de geocódigos distintos por aviso. O vídeo mostra as geometrias de 56729, 56731 e 56732. O aviso de baixa umidade de 17/12 estava agendado para depois do corte. [JSON oficial coletado às 05h30](bruto/inmet_avisos_ativos.json)

## Queimadas e satélite

- **INPE Queimadas.** O GOES-19 registrou 1.050 detecções de calor no Pará e 2.373 no Brasil em 16/12 UTC. A cena agrega pontos próximos para leitura do mapa e os contadores mantêm a contagem integral. O CSV de 17/12 ainda era parcial. [CSV de 16/12](bruto/inpe_focos_diario_br_20261216.csv)
- **NASA GIBS / GOES-19.** 48 quadros infravermelhos de 16/12 às 05h a 17/12 às 05h BRT, com intervalo usual de 30 min e de 1 h entre 16h30 e 17h30 do dia 16. A imagem regional geocolor usa o recorte −76, −35, −33, 7 sobre a base cartográfica Blue Marble, reaproveitada da edição anterior. [Quadros e horários](../sat/web/ir_tempos.json)

## Previsão Open-Meteo · 17 a 23/12

Cada barra soma a chuva prevista nos pontos das 27 capitais. A linha mostra a média das máximas diárias desses pontos. Hoje também é previsão. Os eixos têm escalas próprias.

| Dia | N | NE | CO | SE | S | Soma (mm) | Máxima média (°C) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qui 17 | 46,8 | 26,6 | 27,2 | 29,3 | 3,8 | 133,7 | 30,6 |
| Sex 18 | 57,3 | 27,0 | 10,8 | 14,0 | 7,4 | 116,5 | 30,9 |
| Sáb 19 | 25,7 | 35,9 | 23,3 | 26,5 | 38,0 | 149,4 | 30,9 |
| Dom 20 | 24,8 | 33,4 | 8,2 | 19,3 | 9,8 | 95,5 | 31,3 |
| Seg 21 | 57,3 | 24,8 | 1,8 | 5,5 | 2,4 | 91,8 | 31,6 |
| Ter 22 | 39,0 | 26,8 | 1,5 | 1,2 | 9,0 | 77,5 | 32,1 |
| Qua 23 | 44,8 | 18,6 | 5,4 | 6,8 | 18,8 | 94,4 | 32,4 |

Total previsto de **758,8 mm** na soma dos pontos das capitais. Sábado (19/12) tem a maior soma diária, 149,4 mm. Norte lidera entre as regiões com 295,7 mm. Teresina pode chegar a 39,4 °C em 23/12, maior máxima pontual do período. Para Manaus, a previsão saiu com 6,5 mm em 17/12 e 36,9 mm em 18/12. [Séries agregadas](bruto/previsao7d.json) · [Valores por capital](bruto/openmeteo_capitais_3d.json)

## Limites da coleta

- Estações horárias INMET devolveram 25 respostas HTTP 204. Chuva observada pelo CEMADEN e avisos pelo feed INMET. [Tentativas](bruto/inmet_estacoes_tentativas.json)
- NOAA METAR respondeu HTTP 502. [Falhas no resumo](bruto/resumo.json)
