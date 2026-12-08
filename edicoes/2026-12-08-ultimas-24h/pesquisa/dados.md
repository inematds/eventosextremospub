# Dados conferidos · 08/12/2026

Corte de `bruto/resumo.json`: 08/12 05h30 BRT (08h30 UTC). Início da janela em 07/12, na mesma hora. Cada acumulado pontual de chuva cobre as 24 h anteriores à leitura da estação.

| Arquivo bruto | Recorte e conferência |
|---|---|
| `bruto/cemaden_getJson2_todas_ufs.json` | Sul: 123,2 mm em Cruzeiro do Sul (RS), sensor 7649, G2-Secretaria da Agricultura, 08/12 às 05h10 BRT. Centro-Oeste: 84,8 mm em Mineiros (GO), sensor 6859, Coqueiros, 05h00. Norte: 80 mm em Calçoene (AP), sensor 17319, G2-160020401A, 05h20. Pinos nas sedes municipais. |
| Mesmo bruto CEMADEN | Soma de 12.211,92 mm·estação em 1.695 pluviômetros do tipo 1, por UF. Conta uma leitura por ID, com acumulado de 24 h não negativo e leitura nas 6 h anteriores ao corte, inclusive no instante do corte. Maiores somas: SP 3.819,90, MG 3.065,95, RS 1.178,00 mm·estação. O resumo automático indica 13.167,4 mm·estação em estações recentes de vários tipos e contém horários posteriores ao corte entre os registros listados. O vídeo usa a mesma filtragem da edição modelo e trunca a parte decimal das somas dos pluviômetros. |
| `bruto/noaa_metar_brasil_24h.json` e `bruto/resumo.json` | Contexto: 2.181 boletins em 108 aeroportos. Teresina (SBTE) registrou 39 °C em 07/12 às 20h UTC, maior valor do recorte METAR. A temperatura observada ficou fora do roteiro para evitar confusão com o pico previsto de sete dias. |
| `bruto/inpe_focos_diario_br_20261207.csv` | 9.132 linhas no dia civil 07/12 UTC. GOES-19: 1.972 detecções de focos no Brasil, 664 no Maranhão e 680 no Pará. O mapa agrupa coordenadas em células de 0,05°. A contagem independente do AQUA_M-T é 1.453. O CSV de 08/12 é parcial e não entra na contagem do vídeo. Detecções não equivalem a incêndios distintos. |
| `bruto/inmet_avisos_ativos.json` | 56617: amarelo, 3.087 geocódigos únicos, 18 UFs, 08/12 das 00h às 23h59. Para 09/12, no mesmo horário: 56628 amarelo, 3.183 geocódigos, e 56629 laranja, 1.064 geocódigos (PR 348, SC 295, RS 410, MS 11). O aviso laranja prevê ventos de 60 a 100 km/h e possibilidade de granizo. Não se somam as contagens dos dois avisos de quarta. |
| `bruto/openmeteo_capitais_3d.json` | São Paulo: previsão de 3,1 mm em 08/12 e 8,3 mm em 09/12 para o ponto da capital. |
| `bruto/previsao7d.json` | Open-Meteo, 08–14/12: 902,3 mm agregados em 27 pontos de capitais (902 mm no vídeo). Segunda 14/12 lidera com 181,2 mm. Soma de 7 dias por região: Norte 271,1, Sul 207,2, Centro-Oeste 162,6, Nordeste 161,3, Sudeste 100,1 mm. Pico das máximas: 40,4 °C em Teresina em 14/12. A linha usa a média das máximas diárias das capitais. |
| `../sat/web/ir_tempos.json` | 49 quadros NASA GIBS/NOAA GOES-19, 07/12 05h a 08/12 05h BRT, de meia em meia hora. A base geocolor é a da edição. O fundo estático Blue Marble foi reaproveitado da edição anterior para cobrir as bordas do recorte regional. |
| `bruto/inmet_estacoes_tentativas.json` | 24 requisições com HTTP 204 e uma conexão encerrada. Sem dados para usar dessa consulta. O feed dos avisos estava disponível. |

A soma observada é em mm·estação. A soma prevista agrega a chuva de um ponto de cada capital. Cada número descreve sua própria amostra.
