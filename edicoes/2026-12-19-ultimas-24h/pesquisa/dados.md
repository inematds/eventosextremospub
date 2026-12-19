# Brutos e números do vídeo · 19/12/2026

Corte da coleta às 05h30 BRT. Veja [resumo.json](bruto/resumo.json).

| Fato | Dado original | Bruto |
|---|---|---|
| Sudeste | Jaú (SP), Jardim Novo Horizonte, ID 7245, 122,2 mm em 24 h até 05h30 BRT | [CEMADEN](bruto/cemaden_getJson2_todas_ufs.json) |
| Sul | Coronel Freitas (SC), ID 17642, 89 mm em 24 h até 05h10 BRT | [CEMADEN](bruto/cemaden_getJson2_todas_ufs.json) |
| Norte | Santana do Araguaia (PA), Balneário, ID 9108, 100,2 mm em 24 h até 05h10 BRT | [CEMADEN](bruto/cemaden_getJson2_todas_ufs.json) |
| Centro-Oeste | Novo Gama (GO), Lago Azul, ID 6864, 46,8 mm em 24 h até 04h40 BRT | [CEMADEN](bruto/cemaden_getJson2_todas_ufs.json) |
| Nordeste e Brasil | 466 detecções de calor no MA e 1.556 no Brasil pelo GOES-19 exclusivamente no dia 18/12 UTC. Contagem de linhas após filtrar satélite; pontos iguais ou próximos são agrupados só no mapa. | [INPE](bruto/inpe_focos_diario_br_20261218.csv) |
| Sábado | Laranja de tempestade (56764) em 675 municípios em áreas de MS, PR, RS, SC e SP. Amarelo de tempestade (56762) em 3.097, amarelo de baixa umidade (56760) em 796 e vermelho de onda de calor (56750) em 147. Cada aviso termina às 23h59. As coberturas podem se sobrepor. | [INMET](bruto/inmet_avisos_ativos.json) |
| Domingo | Amarelo de tempestade (56765), 00h–23h59, 1.604 municípios em GO, MG, MS, PR, RJ, RS, SC e SP. Open-Meteo prevê soma de 65,1 mm nas capitais e máxima de 38,9 °C em Teresina. | [INMET](bruto/inmet_avisos_ativos.json) e [Open-Meteo](bruto/previsao7d.json) |
| Semana | De 19 a 25/12, 649,8 mm previstos ao somar as 27 capitais. Sábado lidera com 161,2 mm; a soma regional mais alta é a das capitais do Norte (244,2 mm). Pico de máxima de 40,4 °C em Cuiabá no dia 24/12. A linha indica a média diária das máximas nas capitais. | [Open-Meteo](bruto/previsao7d.json), [capitais](bruto/openmeteo_capitais_3d.json) |
| Volumes medidos | Soma dos pluviômetros ao corte: 14.844,29 mm·estação em 1.831 estações. RS 3.949,40; SP 2.907,13; PR 2.638,74 mm·estação. A cena refaz a soma por UF dos acumulados móveis de 24 h com leitura nas seis horas até o corte. O consolidado (15.397,8 mm·estação, 1.910 estações) inclui 79 leituras com carimbo acima do corte; foram excluídas da edição. | [CEMADEN bruto](bruto/cemaden_getJson2_todas_ufs.json) e [consolidado](bruto/resumo.json) |
| Satélite | Infravermelho GOES-19/NASA GIBS de 18/12 05h a 19/12 05h BRT, 48 quadros; salto de uma hora entre 16h e 17h BRT no dia 18. Recorte Geocolor de 76°W a 33°W e de 35°S a 7°N. | [Tempos IR](../sat/web/ir_tempos.json) |
| Triagem NOAA | 39 °C em Petrolina e Paulo Afonso às 16h BRT de sexta, temperatura observada nos aeroportos; ficou fora do roteiro. | [NOAA METAR](bruto/noaa_metar_brasil_24h.json) |

O total medido agrega pontos com densidades e horários de leitura diferentes. O previsto agrega apenas as capitais. As duas somas descrevem conjuntos distintos. Estações horárias INMET retornaram HTTP 204 em 25 pedidos. Medições de chuva vieram do CEMADEN.

O fundo cartográfico mundial é o Blue Marble de referência reutilizado da edição modelo. As camadas GOES-19 sobrepostas são da edição de 19/12.
