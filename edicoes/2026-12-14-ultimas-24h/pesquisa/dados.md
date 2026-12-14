# Dados conferidos | 14/12/2026

A janela de `bruto/resumo.json` vai de 13/12 às 05h30 a 14/12 às 05h30 BRT (08h30 UTC em ambas as datas). O acumulado de chuva de cada estação termina na hora da própria leitura.

| Região | Observação | Bruto e horário |
|---|---|---|
| Sul | 223,4 mm em 24 h em Porto Vera Cruz (RS), maior leitura da amostra | `bruto/cemaden_getJson2_todas_ufs.json`, estação 17072 / G2-431507302A, 14/12 às 05h30 BRT |
| Sudeste | 75,6 mm em 24 h em Ibatiba (ES) | Mesmo bruto, estação Centro, 9772, 14/12 às 05h00 BRT |
| Nordeste | 39 °C no aeroporto de Juazeiro do Norte (CE) | `bruto/noaa_metar_brasil_24h.json`, SBJU, METAR 131800Z, 13/12 às 15h00 BRT |
| Centro-Oeste | 32,6 mm em 24 h em Novo Gama (GO) | Bruto CEMADEN, estação Lago azul, 6864, 14/12 às 05h20 BRT |
| Norte e Brasil | 1.919 detecções no Pará e 3.306 no Brasil | `bruto/inpe_focos_diario_br_20261213.csv`, filtro GOES-19, dia civil de 13/12 UTC. Um mesmo incêndio pode gerar várias detecções |
| Brasil | 18.101,55 mm·estação em 1.318 pluviômetros | Bruto CEMADEN. Uma leitura por ID, acumulado válido e carimbo entre 6 h antes do corte e o corte. Maiores somas: RS 11.749,20, MG 2.936,20 e SC 534,15 mm·estação |
| Satélite | 48 quadros IR de 13/12 às 05h00 a 14/12 às 05h00 BRT, com salto de 1 h antes do último quadro | `../sat/web/ir_tempos.json`, GOES-19/NASA GIBS. GeoColor com recorte -76,-35,-33,7, sobre fundo global Blue Marble reaproveitado da edição modelo |

O agregado de `resumo.json` traz 18.299,6 mm·estação em 1.376 estações. A réplica com limite explícito no corte de 08h30 UTC retira 58 carimbos posteriores. A narração e o contador truncam para 18.101. A medida agrega volumes pontuais da rede e depende da quantidade e distribuição de pluviômetros. A soma da previsão nas capitais usa outro conjunto de pontos.

## Vigência e previsão

- `bruto/inmet_avisos_ativos.json` no corte: 56696 (vermelho de tempestade, 145 municípios gaúchos, até 09h de 14/12), 56690 (laranja de tempestade, 838 municípios em RS, SC e PR, até 12h), 56692 (amarelo, 1.304, até 23h59) e 56663 (vermelho de onda de calor, 147 municípios em áreas de BA, PI, TO, MG e GO, até 23h59). Cada contagem é por aviso; as áreas podem se sobrepor.
- Para 15/12, o mesmo bruto registra o aviso amarelo 56698, com 2.204 municípios, de 00h01 a 23h59 BRT.
- `bruto/openmeteo_capitais_3d.json`: chuva prevista no ponto de Porto Alegre de 37,8 mm na segunda e 13,8 mm na terça.
- `bruto/previsao7d.json`: as 27 capitais somam 119,6 / 114,3 / 229,9 / 123,3 / 113,3 / 100,8 / 118,6 mm previstos de segunda a domingo (14–20/12). O maior total diário é o de quarta (16). O total semanal é 919,8 mm. Por região: Norte 223,1, Centro-Oeste 216,5, Sudeste 188,6, Nordeste 150,4 e Sul 141,2 mm. A maior temperatura entre os pontos das capitais é 39,9 °C em Teresina, em 17 e 18/12. O gráfico usa as médias das máximas diárias nas 27 capitais. O número inteiro do painel de volumes e da fala é truncado para 919 mm.

## Falha da coleta

Estações horárias do INMET: 24 respostas HTTP 204 e uma conexão encerrada. Fonte substituída por leituras de chuva do CEMADEN e temperatura NOAA/METAR. Os avisos do INMET foram coletados.
