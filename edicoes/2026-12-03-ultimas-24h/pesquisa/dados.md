# Dados de 03/12/2026

A janela de `bruto/resumo.json` vai de 02/12 às 05h30 a 03/12 às 05h30 BRT (08h30 UTC). Cada pluviômetro informa suas 24 h até o horário da última leitura.

| Arquivo bruto | Dado conferido | Uso |
|---|---|---|
| `bruto/cemaden_getJson2_todas_ufs.json` | Cacoal (RO) 76,0 mm, sensor 18253, às 05h30. Guarujá (SP) 70,29 mm, sensor 3650, às 04h50. Barão de Melgaço (MT) 62,2 mm, sensor 7885, às 05h00. Horários de 03/12 em BRT. | 76, 70 e 62 mm no vídeo, valores inteiros por truncamento. Os pinos localizam os municípios. |
| Mesmo bruto CEMADEN | 16.904,45 mm·estação em 1.869 pluviômetros. Maiores somas: MG 5.365,88, SP 3.968,00 e PR 1.869,80 mm·estação. | Uma leitura por estação tipo 1, `acc24hr` não negativo, última leitura após 02h30 BRT e até o corte. Contador e ranking mostram inteiros. |
| `bruto/inpe_focos_diario_br_20261202.csv` | 498 no Maranhão, 275 no Pará, 1.395 no Brasil. | Satélite de referência AQUA_M-T, dia fechado de 02/12 UTC. O mapa agrupa detecções próximas. A coleta parcial de 03/12 ficou fora. |
| `bruto/inmet_avisos_ativos.json` | 56576 (amarelo, 1.997), 56578 (laranja, 500) e 56579 (amarelo, 2.284 municípios). | Contagem de geocódigos únicos por aviso. Vigência de cada polígono em `noticias.md`. |
| `bruto/openmeteo_capitais_3d.json` | Rio Branco: 24,3 mm previstos na sexta, 04/12. | Contador e fala usam 24 mm. Cada capital corresponde a um ponto do modelo. |
| `bruto/previsao7d.json` | 1.178,4 mm somados nas 27 capitais de 03 a 09/12. Domingo (06/12) tem a maior soma, 303,0 mm. O Norte lidera: 398,4 mm. Teresina chega a 39,5 °C no modelo em 07 e 08/12. | Barras somadas por região: N 398,4, NE 142,7, CO 246,8, SE 313,3 e S 77,2 mm. A linha mostra a média das máximas das capitais. Todas as barras representam previsão. |
| `../sat/web/ir_tempos.json` | 47 imagens GOES-19, de 02/12 às 05h a 03/12 às 05h BRT. | Série da abertura, geocolor do dia com bordas suavizadas e fundo estático Blue Marble da edição de 01/12. |

O resumo automático CEMADEN deu 34.166,0 mm·estação em 2.041 estações recentes. Inclui uma leitura de 15.631,4 mm em Pedro Alexandre (BA), em estação tipo 5, sem confirmação independente. A agregação editorial foi refeita sobre os pluviômetros tipo 1, conforme o filtro usado em 01/12. O total observado soma leituras de pluviômetros (mm·estação). A previsão soma os pontos do modelo nas capitais.

O resumo bruto registrou 25 consultas sem dados nas estações horárias do INMET (HTTP 204). O feed NOAA METAR retornou HTTP 504. Os avisos oficiais INMET estão no bruto. As medições usadas vêm de CEMADEN, Simepar e INPE.
