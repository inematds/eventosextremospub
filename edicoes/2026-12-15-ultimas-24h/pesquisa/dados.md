# Dados brutos e critérios · 15/12/2026

Corte do coletor em [resumo.json](bruto/resumo.json) às 08h30 UTC (05h30 de Brasília). Janela das últimas 24 h desde 14/12 às 05h30 de Brasília.

## Medições

- **CEMADEN.** Em [cemaden_getJson2_todas_ufs.json](bruto/cemaden_getJson2_todas_ufs.json), Maragogi (AL), estação 6558, Centro, mediu 109,06 mm em 24 h até 08h20 UTC. Itaquiraí (MS), estação 7920, Centro, mediu 76,8 mm em 24 h até 08h30 UTC. Seberi (RS), estação 17080, mediu 154,4 mm até 08h10 UTC. Arapuã (PR), 141,88 mm até 08h20 UTC, e Limeira (SP), 112,23 mm até 07h40 UTC, são destaques adicionais da coleta.
- **Soma dos pluviômetros.** O resumo tem 5.862 estações, 1.588 leituras recentes e 24.014,6 mm·estação. Reprocessamento do bruto com valor não negativo, uma leitura por estação e carimbo entre corte menos seis horas (exclusivo) e corte (inclusivo) resulta em 1.531 estações e 23.059,46 mm·estação. O agregado do coletor inclui carimbos depois do corte durante a coleta. Os maiores totais filtrados, em mm·estação, são SP 7.028,49 (395 estações), PR 5.688,67 (141) e RS 4.182,60 (312). No painel o total e o ranking aparecem truncados na unidade. Cada sensor contribui com seu próprio acumulado móvel de 24 h. O resultado é a soma dos pluviômetros e depende da distribuição e da disponibilidade das estações.
- **INPE.** [Arquivo diário 14/12](bruto/inpe_focos_diario_br_20261214.csv), data GMT, filtrado por GOES-19. Foram 1.224 detecções no Pará e 3.306 no Brasil, com 1.073 no Maranhão e 533 no Amapá. Uma detecção é um registro de calor e o satélite pode detectar o mesmo evento em passagens diferentes. O mapa agrupa coordenadas semelhantes para legibilidade. O total nacional coincide com o da edição anterior, mas a data e a contagem do Pará são diferentes. O recorte móvel do resumo tem 3.391 registros GOES-19 e responde a outro intervalo.
- **NOAA METAR.** [Bruto](bruto/noaa_metar_brasil_24h.json) e resumo registram 2.191 observações em 108 aeroportos. Temperatura de 38 °C em Paulo Afonso (SBUF), 14/12 às 17h UTC, e Teresina (SBTE), 14/12 às 19h UTC. O METAR SBCT de 14/12 às 19h05 UTC traz rajada de 47 nós. Esses números são contexto e ficaram fora da fala.
- **INMET estações.** Foram 25 retornos HTTP 204. A edição usa o CEMADEN para chuva medida e o feed oficial do INMET para os avisos. Evidência em [inmet_estacoes_tentativas.json](bruto/inmet_estacoes_tentativas.json) e em `resumo.json → falhas`.

## Observação de satélite

[NASA GIBS / NOAA GOES-19](https://gibs.earthdata.nasa.gov/) em [ir_tempos.json](../sat/web/ir_tempos.json). São 49 quadros IR de meia em meia hora entre 14/12 08h UTC e 15/12 08h UTC, ou 05h a 05h de Brasília. Recorte original do geocolor em longitude −76 a −33, latitude −35 a 7.

## Avisos INMET

| ID | Tipo | Nível | Municípios no aviso | Vigência de Brasília |
|---|---|---|---:|---|
| 56707 | Tempestade | Amarelo | 2.739 | 15/12, 00h–23h59 |
| 56708 | Tempestade | Laranja | 872 | 15/12, 00h–23h59. Áreas de MS, PR, SC e SP |
| 56700 | Onda de calor | Vermelho | 147 | 09/12 às 10h55–16/12 às 23h59. Áreas de BA, GO, MG, PI e TO |
| 56709 | Tempestade | Amarelo | 2.123 | 16/12, 00h–23h59 |

Fonte [inmet_avisos_ativos.json](bruto/inmet_avisos_ativos.json), geocódigos distintos por aviso. As áreas podem se sobrepor. O aviso 56700 aparece também na categoria futuro porque continua vigente em 16/12.

## Previsão de hoje, amanhã e sete dias

[Open-Meteo best_match](https://open-meteo.com/), [rodada local](bruto/previsao7d.json) e [capitais](bruto/openmeteo_capitais_3d.json). Campo Grande tem previsão de 10,8 mm em 15/12 e 21,5 mm em 16/12. A tabela soma os pontos das 27 capitais. A linha do gráfico representa a média das máximas diárias das capitais.

| Dia | N | NE | CO | SE | S | Soma (mm) | Média das máximas (°C) | Pico previsto (°C, Teresina) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ter 15/12 | 16,5 | 9,1 | 35,6 | 5,4 | 17,2 | 83,8 | 31,9 | 38,6 |
| qua 16/12 | 33,8 | 21,7 | 49,3 | 44,0 | 21,3 | 170,1 | 31,0 | 38,8 |
| qui 17/12 | 37,7 | 24,6 | 21,5 | 45,6 | 4,5 | 133,9 | 30,7 | 39,6 |
| sex 18/12 | 45,1 | 36,2 | 9,5 | 9,9 | 3,0 | 103,7 | 30,8 | 39,7 |
| sáb 19/12 | 25,2 | 40,0 | 14,1 | 21,9 | 101,7 | 202,9 | 30,9 | 38,3 |
| dom 20/12 | 11,1 | 31,9 | 23,4 | 19,6 | 37,4 | 123,4 | 31,1 | 37,3 |
| seg 21/12 | 36,8 | 21,8 | 25,8 | 10,8 | 9,2 | 104,4 | 31,2 | 37,8 |
| 7 dias | 206,2 | 185,3 | 179,2 | 157,2 | 194,3 | 922,2 | | |

Sábado tem a maior soma diária. As capitais do Norte têm a maior soma regional no período, e Florianópolis tem o maior acumulado entre capitais, 121,7 mm. O pico de temperatura projetado é 39,7 °C em Teresina na sexta. A fala usa a parte inteira de 922,2 mm. Diferenças de décimos nas somas exibidas vêm do arredondamento no coletor.

O fundo global do mapa reutiliza a imagem Blue Marble da edição de 14/12. Geocolor e sequência IR são da coleta desta edição.
