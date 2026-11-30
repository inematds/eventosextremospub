# Dados de 30/11/2026

O corte de `bruto/resumo.json` vai de 29/11 às 05h30 a 30/11 às 05h30 em Brasília (08h30 UTC). A chuva de cada pluviômetro cobre as 24 horas até sua última leitura.

| Fonte e arquivo bruto | Dado conferido | Recorte |
|---|---|---|
| CEMADEN · `bruto/cemaden_getJson2_todas_ufs.json` | **103,55 mm** em Santos Dumont (MG), sensor 3663, Córrego do Ouro; **88,48 mm** em Porto Velho (RO), sensor 3151, AC São Sebastião | 24 h até 05h10 e 05h30 BRT de 30/11, respectivamente |
| CEMADEN · mesmo bruto | **43,6 mm** em Lagoa Santa (GO), sensor 18209; **41,19 mm** em Itapema (SC), sensor 3991, Ilhota | 24 h até 05h10 e 05h20 BRT de 30/11, respectivamente. As marcações no mapa indicam os municípios |
| CEMADEN · mesmo bruto | **8.502,04 mm·estação** na soma por UF de **1.093 pluviômetros**. MG 3.280,35, SP 1.662,83 e SC 800,79 mm·estação | Um registro por sensor tipo 1, `acc24hr` não negativo, última leitura após 02h30 e até 08h30 UTC. Narração e ranking usam inteiros truncados |
| INPE Queimadas · `bruto/inpe_focos_diario_br_20261129.csv` | **386** focos de calor no Maranhão, **1.029** no Brasil | Dia 29/11 UTC; satélite de referência AQUA_M-T. A contagem é de detecções, com pontos próximos agrupados apenas no mapa. CSV parcial de 30/11 fora |
| INMET · `bruto/inmet_avisos_ativos.json` | **1.394** municípios no aviso amarelo 56542 de chuvas intensas em 30/11. **585** municípios no aviso laranja 56546 de tempestade em 01/12, em RS, SC, PR e MS, com risco de granizo e rajadas de **60–100 km/h** | Contagem por geocódigo único dentro de cada aviso. Demais avisos e vigências em `noticias.md` |
| Open-Meteo · `bruto/openmeteo_capitais_3d.json` | **9,5 mm** previstos para Rio de Janeiro em 30/11 e **3,8 mm** para Florianópolis em 01/12 | Chuva diária nos pontos do modelo para as capitais. Os avisos do INMET cobrem áreas mais amplas |
| Open-Meteo · `bruto/previsao7d.json` | **1.072,2 mm** previstos na soma das 27 capitais de 30/11 a 06/12. Domingo (06/12) tem maior soma diária, **272,6 mm**. Norte soma **349,9 mm**, maior total regional. Teresina tem o maior pico da série, **39,3 °C** em 30/11 e 01/12 | N 349,9; NE 171,6; CO 215,9; SE 245,9; S 88,9 mm. Linha do gráfico: média diária das máximas nas capitais. Modelo best_match |
| NOAA METAR · `bruto/noaa_metar_brasil_24h.json` e `bruto/resumo.json` | **38 °C** medidos nos aeroportos de Teresina (SBTE) e Itaituba (SBIH) | 29/11, 16h00 e 18h00 BRT, respectivamente. Contexto de pesquisa |
| NASA GIBS / NOAA GOES-19 · `../sat/web/ir_tempos.json` | Sequência IR de 29/11 às 05h00 a 30/11 às 05h00 BRT, com **48 dos 49 quadros** disponíveis. Geocolor da coleta e Blue Marble estático reaproveitado do modelo | O IR das 16h30 BRT de 29/11 saiu inteiramente preto. A cena pula esse quadro e interpola os dois vizinhos |

O resumo automático do CEMADEN soma **10.218,2 mm·estação** em **1.181 estações** de vários tipos, inclusive uma leitura de tipo 5 de **1.148,8 mm** em Aquidabã (SE). A soma editorial aplica o mesmo critério de pluviômetros de tipo 1 da edição modelo. São duas redes de pontos distintas, CEMADEN para o observado e Open-Meteo para o previsto. Cada soma descreve sua rede e não representa lâmina média do Brasil.

O INMET retornou HTTP 204 nas 25 consultas de estações horárias sem credencial. Os avisos foram coletados normalmente, e as observações disponíveis vieram de CEMADEN, NOAA e INPE. Evidência local em `bruto/inmet_estacoes_tentativas.json` e `bruto/resumo.json`.
