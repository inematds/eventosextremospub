# Dados conferidos · 06/12/2026

A janela em `bruto/resumo.json` vai de 05/12 às 08h30 a 06/12 às 08h30 UTC, equivalentes a 05h30 no horário de Brasília. Os acumulados observados de chuva terminam no horário de leitura de cada sensor.

| Arquivo bruto | Recorte usado |
|---|---|
| `bruto/cemaden_getJson2_todas_ufs.json` | São Paulo de Olivença (AM): 92,4 mm às 05h20 BRT, sensor 9731. União de Minas (MG): 76 mm às 05h10 BRT, sensor 19581. Rio Verde (GO): 52,2 mm às 05h10 BRT, sensor 6782. Todos de 24 h. Os pinos marcam as sedes municipais. |
| Mesmo bruto CEMADEN | Soma dos pluviômetros do tipo 1, com uma leitura não negativa por sensor, nas 6 h anteriores ao corte. Total 14.943,81 mm·estação em 1.479 pluviômetros. Maiores somas por UF: SP 4.807,35, MG 4.573,17 e RJ 1.832,84 mm·estação. A soma automática de todos os tipos em `resumo.json` retornou 16.296,8 mm·estação em 1.623 estações. O filtro dos pluviômetros segue o da edição de 05/12. |
| `bruto/noaa_metar_brasil_24h.json` | SBFI às 08h UTC de 06/12 (05h BRT), direção 060°, rajada de 26 nós. Conversão com 1,852 km/h por nó: 48,152 km/h. O vídeo exibe 48 km/h. O METAR também informa chuva fraca e trovoada nas proximidades. |
| `bruto/inpe_focos_diario_br_20261205.csv` | 8.253 linhas em 05/12 UTC, com 1.740 detecções GOES-19, das quais 406 no Maranhão e 615 no Pará. Não há linhas AQUA_M-T no CSV. A cena agrupa posições em células de 0,05° para o mapa. O arquivo parcial de 06/12 não entra. |
| `bruto/inmet_avisos_ativos.json` | Geocódigos únicos por aviso: 56603 (1.256), 56602 (3.005), 56611 (309), 56606 (2.049). Os avisos de tempestade usam os polígonos oficiais. Riscos e validades estão em `noticias.md`. |
| `bruto/openmeteo_capitais_3d.json` | São Paulo, 16,3 mm previstos em 06/12. Manaus, 44,9 mm previstos em 07/12. Previsões para um ponto por capital. |
| `bruto/previsao7d.json` | 944,6 mm somados entre os 27 pontos de capitais, de 06 a 12/12. Segunda (07/12) é o maior dia do recorte, 169,2 mm. Por região: N 309,4, S 165,1, SE 163,7, CO 154,7 e NE 151,7 mm. Maior pico previsto: Teresina, 40,6 °C em 07/12. A linha do gráfico mostra a média das 27 máximas diárias. |
| `../sat/web/ir_tempos.json` | 49 quadros de infravermelho GOES-19 pela NASA GIBS, de 05/12 às 05h a 06/12 às 05h BRT. O Blue Marble usado no fundo foi reaproveitado da edição de 05/12. |

Os dois totais narrados foram truncados para 14.943 mm·estação observados e 944 mm previstos. O primeiro soma leituras de pluviômetros e o segundo soma a chuva prevista para os pontos das capitais. Cada soma descreve seu próprio conjunto de pontos.

A série de estações do INMET devolveu HTTP 204 em 25 tentativas. Evidência em `bruto/inmet_estacoes_tentativas.json` e `bruto/resumo.json`. O feed oficial de avisos veio normalmente e cobre 06 e 07/12.
