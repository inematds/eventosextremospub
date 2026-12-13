# Dados conferidos | 13/12/2026

A janela da coleta de `bruto/resumo.json` vai de 12/12 08h30 a 13/12 08h30 UTC (05h30 de Brasília). Cada acumulado pluviométrico de 24 h termina no horário da estação. As previsões e as detecções pelo satélite têm recortes próprios.

## Observações

| Área | Dado | Evidência |
|---|---|---|
| Nordeste | 87 mm em 24 h no Doron, Salvador (BA) | `bruto/cemaden_getJson2_todas_ufs.json`, 13558, leitura às 05h10 BRT de 13/12, estação Doron, tipo 10. |
| Sul | 75,2 mm em 24 h em Quaraí (RS) | Mesmo bruto, 17900 / G2-431530502A, às 05h10 BRT. Outra estação de Quaraí, Vila José Carlos, tinha 67,0 mm às 04h40. |
| Sudeste | 56 mm em 24 h em Rio Preto (MG) | Mesmo bruto, 19516 / G2-315590002A, às 05h10 BRT. |
| Centro-Oeste | 56,4 mm em 24 h em Petrolina de Goiás (GO) | Mesmo bruto, 18211 / G2-521680901A, às 05h10 BRT. |
| Norte e Brasil | 1.252 detecções no Pará e 3.423 no Brasil | `bruto/inpe_focos_diario_br_20261212.csv`, filtro GOES-19 em 12/12 UTC. Cada linha é uma detecção. Um fogo pode aparecer mais de uma vez. A soma móvel de `resumo.json` segue outra janela e ficou fora da peça. |
| Brasil | Soma dos pluviômetros: 12.164,74 mm·estação em 1.812 estações | Mesmo bruto CEMADEN, um registro por ID, acumulado não negativo e leitura com idade menor que 6 h até o corte. Maiores somas: MG 3.875,26, RS 1.980,00, SP 1.302,67 mm·estação. A fala e o contador de 24 h truncam para 12.164, sem arredondar para cima. |
| Satélite | 49 quadros IR, de 12/12 às 05h a 13/12 às 05h BRT | `../sat/web/ir_tempos.json` e JPEGs GOES-19 via NASA GIBS. GeoColor usa bbox -76,-35,-33,7. O fundo global Blue Marble foi reaproveitado da edição modelo. |

O agregado original do CEMADEN em `resumo.json` é 12.722,4 mm·estação e inclui leituras carimbadas após o corte de 08h30 UTC. A edição recompôs a soma por UF com o limite superior explícito. mm·estação representa soma de leituras pontuais e é sensível à distribuição da rede.

## Avisos e previsão

- `bruto/inmet_avisos_ativos.json`: 13/12, laranja 56671 (769), amarelo 56688 (2.793), vermelho de calor 56663 (147). Em 14/12, laranja 56690 (838, até 12h), amarelo 56686 (1.799, até 23h59) e continua o vermelho de calor até 23h59. Contagens de geocódigos únicos por aviso. Há sobreposição possível entre avisos.
- `bruto/openmeteo_capitais_3d.json` e `bruto/resumo.json`: Porto Alegre tem previsão de 1,4 mm no domingo e 27,9 mm na segunda no ponto da capital. O prognóstico de mais de 120 mm em 12 h da Defesa Civil RS se refere a pontos de outras áreas do estado.
- `bruto/previsao7d.json`: 855,8 mm somados nas 27 capitais em 13–19/12. Centro-Oeste 218,9, Norte 202,0, Sudeste 177,9, Nordeste 135,5 e Sul 121,5 mm somados. Quarta (16/12) lidera com 185,9 mm na soma das capitais. Teresina pode atingir 39,9 °C na quarta (16/12), maior máxima prevista no conjunto. O gráfico empilha chuva dos pontos das capitais e a linha mostra a média diária de suas temperaturas máximas. Todas as barras e a linha são previsão desde domingo.
- O gráfico exibe 855,8 mm. No painel e na fala de volumes, o inteiro exibido para as capitais é 855 mm por truncamento. As duas somas, medida e prevista, têm redes, janelas e métodos diferentes.

## Limites da coleta

- Estações INMET: 25 respostas HTTP 204 em `bruto/inmet_estacoes_tentativas.json`. NOAA/METAR: HTTP 504 em `bruto/resumo.json`. A edição usa chuvas observadas pelo CEMADEN e trata os riscos de vento como previsão.
- As páginas individuais do INMET não exibiram o conteúdo ao leitor web. Vigência, área e risco foram conferidos no feed oficial em `bruto/inmet_avisos_ativos.json`.
