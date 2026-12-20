# Dados de 20/12/2026

Coleta de referência às 08h30 UTC (05h30 BRT), janela desde 19/12 às 08h30 UTC. Fonte do corte: bruto/resumo.json. Horas a seguir em BRT.

## Chuva medida · CEMADEN

Fonte: bruto/cemaden_getJson2_todas_ufs.json, campo `acc24hr`. Cada acumulado se refere às 24 h anteriores à leitura daquela estação. O filtro usa a última leitura disponível entre 02h30 e 08h30 UTC do dia 20 (limite superior no corte), com acumulado numérico não negativo.

| Ponto | ID | Leitura em 20/12 | Acumulado |
|---|---:|---:|---:|
| Dourados (MS), Centro | 7919 | 04h40 | 88,2 mm |
| Cocal do Sul (SC), G2-420425101A | 17640 | 05h10 | 80,2 mm |
| Brasil Novo (PA), G2-150172502A | 19884 | 05h10 | 71,6 mm |
| Nova Iguaçu (RJ), Riachão | 3728 | 05h10 | 64,74 mm |

A soma dos **1.745 pluviômetros** elegíveis é **16.346,28 mm·estação**. As maiores somas por UF no corte são SP 3.993,62, SC 3.111,82 e MG 2.681,69 mm·estação. O ranking do painel trunca os decimais. A agregação automática em bruto/resumo.json aponta 17.051,2 mm·estação (1.802 estações) e inclui 57 leituras posteriores ao corte. O roteiro e o painel usam a soma recalculada por UF com o corte. A unidade expressa a soma de leituras pontuais.

## Avisos · INMET

Fonte: bruto/inmet_avisos_ativos.json, complementada pelos índices por UF de bruto/resumo.json.

- **56773 | Tempestade, Perigo Potencial (amarelo)**. De 20/12 00h a 23h59, 3.245 municípios em 15 estados e no DF. Rajadas previstas de 40 a 60 km/h, possibilidade de granizo.
- **56776 | Baixa Umidade, Perigo Potencial (amarelo)**. De 18/12 09h28 até 21/12 22h, 796 municípios em áreas de AL, BA, CE, MA, MG, PB, PE, PI, RN e SE.
- **56774 | Tempestade, Perigo Potencial (amarelo)**. De 21/12 00h a 23h59, 1.352 municípios em áreas de AC, AM, ES, GO, MG, MS, MT, RJ, RO e SP.

## Focos de calor · INPE

Fonte: bruto/inpe_focos_diario_br_20261219.csv. Filtro por satélite GOES-19 e data UTC 19/12: **1.361 detecções no Brasil, 189 no Maranhão**. Cada registro é uma detecção do satélite. O mapa reúne sobreposições em células de 0,05°. O CSV parcial de dia 20 e a soma agregada dos dois dias não entram no vídeo.

## Previsão · Open-Meteo

Fonte: bruto/previsao7d.json e bruto/openmeteo_capitais_3d.json (soma do modelo nos pontos das 27 capitais). São agregações de valores pontuais em milímetros. As séries diárias e o total do bruto têm arredondamento independente.

| Dia | Soma prevista | Média das máximas | Maior máxima prevista |
|---|---:|---:|---|
| Dom 20/12 | 81,6 mm | 31,9 °C | Teresina 38,6 °C |
| Seg 21/12 | 55,1 mm | 31,9 °C | Cuiabá 39,3 °C |
| Ter 22/12 | 60,4 mm | 32,4 °C | Cuiabá 39,1 °C |
| Qua 23/12 | 61,6 mm | 32,7 °C | Cuiabá 39,7 °C |
| Qui 24/12 | 56,2 mm | 33,5 °C | Cuiabá 38,9 °C |
| Sex 25/12 | 76,6 mm | 33,4 °C | Cuiabá 40,1 °C |
| Sáb 26/12 | 85,6 mm | 33,2 °C | Cuiabá 39,7 °C |

Total da previsão: **477,1 mm somados**. Por região: N 195,8; NE 117,4; CO 47,7; SE 46,2; S 70,0 mm. O domingo tem sua maior soma regional nas capitais do Sudeste (32,1 mm), e a segunda nas do Norte (27,6 mm).

## Satélite e limites

GOES-19 IR em ../sat/web/ir_tempos.json, 49 imagens com passo de 30 min entre 19/12 05h e 20/12 05h, BRT. Geocolor da coleta e fundo cartográfico Blue Marble reaproveitado da edição anterior.

INMET observações horárias: 25 respostas HTTP 204. NOAA METAR: HTTP 502. Nenhuma observação dessas fontes entrou no roteiro. O portal de avisos individual pediu JavaScript ou não abriu no leitor. Os dados de vigência, abrangência e os polígonos foram extraídos do bruto oficial.
