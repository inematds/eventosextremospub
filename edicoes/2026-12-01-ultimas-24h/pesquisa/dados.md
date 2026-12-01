# Dados de 01/12/2026

A janela de `bruto/resumo.json` vai de 30/11 às 05h30 a 01/12 às 05h30 em Brasília (08h30 UTC). Cada acumulado de chuva observado cobre 24 horas até a última leitura do respectivo pluviômetro.

| Fonte e arquivo bruto | Dado conferido | Recorte |
|---|---|---|
| CEMADEN · `bruto/cemaden_getJson2_todas_ufs.json` | Lins (SP), **124,6 mm**, sensor 19815 (G2-352710802A); Itaquiraí (MS), **49,8 mm**, sensor 7920 (Centro) | Leituras de 01/12 às 05h10 e às 05h30 BRT. Os pinos marcam os municípios. Em Lins, outros dois sensores marcaram 121,4 e 120,4 mm. |
| CEMADEN · mesmo bruto | **16.254,47 mm·estação** somados em **1.362 pluviômetros**. Maiores somas por UF: SP **6.691,94**, MG **3.565,48**, RJ **1.805,80** mm·estação. | Um registro por sensor tipo 1, `acc24hr` não negativo, última leitura após 02h30 e até 08h30 UTC. A fala, o contador agregado e o ranking exibem inteiros truncados. |
| INPE Queimadas · `bruto/inpe_focos_diario_br_20261130.csv` | **104** focos de calor no Maranhão, **1.174** no Pará e **1.610** no Brasil | Dia fechado de 30/11 UTC, satélite de referência AQUA_M-T. Focos são detecções térmicas. O mapa agrupa detecções próximas para visualização. A coleta parcial de 01/12 fica fora. |
| INMET · `bruto/inmet_avisos_ativos.json` | Tempestade, **2.611** municípios no amarelo 56545; **750** no laranja 56552; **2.675** no amarelo de amanhã 56554 | Geocódigos únicos dentro de cada aviso. Vigências e áreas em `noticias.md`. |
| Open-Meteo · `bruto/openmeteo_capitais_3d.json` | **10,2 mm** previstos na cidade de São Paulo em 01/12. Em Curitiba, rajadas máximas previstas de **64,4 km/h** em 02/12, ditas como 64 km/h. | São pontos do modelo para as capitais. A previsão municipal pode ser distinta das faixas regionais dos avisos. |
| Open-Meteo · `bruto/previsao7d.json` | **1.073,6 mm somados** nas 27 capitais de 01 a 07/12. Domingo (06/12) lidera a soma diária (**214,2 mm**), Norte lidera a soma regional (**361,5 mm**). Maior máxima da série: **39,3 °C** em Teresina em 07/12. | Totais por região N 361,5; NE 163,1; CO 229,4; SE 221,7; S 97,9 mm. Modelo best_match. Linha no gráfico: média das máximas diárias das capitais. Inteiro truncado para o contador semanal. |
| NOAA · `bruto/noaa_metar_brasil_24h.json` e `bruto/resumo.json` | 2.147 observações em 108 aeroportos. Teresina (SBTE), **39 °C** às 17h00 BRT; Aeroporto Regional de Jericoacoara (SBJE), rajada de 28 nós, às 13h00 BRT. | Observações de 30/11. Contexto de pesquisa. |
| NASA GIBS / NOAA GOES-19 · `../sat/web/ir_tempos.json` | Série de 49 quadros desde 30/11 às 05h00 até 01/12 às 05h00 BRT. | Geocolor da coleta, bordas suavizadas, fundo estático Blue Marble da edição modelo. |

O resumo bruto do CEMADEN registra 24.055,1 mm·estação e inclui estações de outros tipos e leituras com carimbo posterior ao corte. Entre elas estão Pedro Alexandre (6.000,2 mm, tipo 5) e Aquidabã (385,6 mm, tipo 5), sem confirmação independente para uso editorial. A soma do vídeo usa a mesma regra de seleção de pluviômetros da edição modelo. Em São Paulo, sensores de Lins corroboram chuva acima de 120 mm no recorte. A soma observada em mm·estação e a soma prevista nas capitais representam redes de pontos diferentes. Nenhuma representa lâmina média do Brasil.

O coletor de estações horárias do INMET recebeu HTTP 204 nas 25 consultas sem credencial (`bruto/inmet_estacoes_tentativas.json`). Os avisos foram coletados e as medições vêm do CEMADEN, NOAA e INPE.
