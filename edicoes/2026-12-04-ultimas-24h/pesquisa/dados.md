# Dados de 04/12/2026

`bruto/resumo.json` delimita a janela de 03/12 às 05h30 a 04/12 às 05h30 BRT (08h30 UTC). Cada acumulado do CEMADEN fecha no horário da última leitura do sensor.

| Arquivo bruto | Dados conferidos |
|---|---|
| `bruto/cemaden_getJson2_todas_ufs.json` | Itapuã do Oeste (RO): 154,8 mm em 24 h, sensor 18258, 04/12 às 05h30. Jampruca (MG): 91,4 mm em 24 h, sensor 17274, 04/12 às 05h20. |
| Mesmo bruto CEMADEN | Soma por UF e nacional de `acc24hr` não negativo, uma leitura por pluviômetro tipo 1 com última leitura após 02h30 e até 05h30 BRT de 04/12. Total de 11.393,80 mm·estação em 1.306 pluviômetros. Maiores somas: MG 3.452,32, RJ 2.043,53 e RO 1.008,38 mm·estação. O vídeo trunca esses totais ao inteiro. |
| `bruto/noaa_metar_brasil_24h.json` | SBPA em 04/12 às 08h UTC (05h BRT): 13 °C em Porto Alegre (RS). É a leitura do aeroporto naquele horário. |
| `bruto/inpe_focos_diario_br_20261203.csv` | Satélite de referência AQUA_M-T: 645 focos no Brasil, 79 no Ceará e 430 no Pará, no dia fechado 03/12 UTC. O mapa agrupa detecções próximas em células de 0,05°. A coleta parcial de 04/12 ficou fora. |
| `bruto/inmet_avisos_ativos.json` | 56585, 122 municípios; 56586, 2.619; 56588, 3.104. São geocódigos únicos por aviso. Datas, risco e áreas em `noticias.md`. |
| `bruto/openmeteo_capitais_3d.json` | Cuiabá: 22,2 mm previstos em 04/12. Rio Branco: 19,8 mm previstos em 05/12. São Paulo: 61,1 mm previstos em 06/12. |
| `bruto/previsao7d.json` | 978,3 mm somados nos pontos das 27 capitais de 04 a 10/12. Domingo, 06/12, lidera por dia (221,5 mm). O Norte lidera por região (325,5 mm). Teresina tem o pico de 40,2 °C em 06/12 e pode ter 40,1 °C em 07/12. Os totais N/NE/CO/SE/S são 325,5 / 125,8 / 219,2 / 234,8 / 73,0 mm. O contador trunca o total a 978 mm. A linha vermelha mostra a média das máximas diárias das 27 capitais. |
| `../sat/web/ir_tempos.json` | 48 quadros GOES-19 em infravermelho, de 03/12 às 05h a 04/12 às 05h BRT. O fundo estático Blue Marble reaproveita o arquivo da edição de 03/12. |

A agregação automática do CEMADEN inclui 27.805,2 mm·estação em 1.423 estações; a leitura de 15.339,6 mm de Pedro Alexandre (BA) pertence a uma estação tipo 5 e ficou fora com o filtro de pluviômetros tipo 1, como na edição de 03/12. A soma das leituras observadas é em mm·estação. A soma de previsão se refere aos pontos do modelo nas capitais. Nenhuma das medidas representa lâmina de chuva sobre o país.

A coleta horária de estações INMET retornou HTTP 204 em 25 consultas. Os avisos INMET e demais séries usadas estão preservados nos brutos. A leitura integral da Agência Brasil e do painel de Blumenau falhou na ferramenta web; o roteiro usa os avisos do INMET, o decreto estadual e observações dos brutos.
