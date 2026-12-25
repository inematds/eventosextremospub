# Dados dos brutos · 25/12/2026

Janela da coleta: 24/12 08h30 UTC a 25/12 08h30 UTC (05h30 BRT). Arquivos em `pesquisa/bruto/`.

## Falhas da coleta (`resumo.json` → falhas)

- `inmet_estacoes`: 25 pedidos, todos 204 (sem token não sai dado de estação).
- `noaa_metar`: HTTP 504 (Gateway Time-out). Não há `noaa_metar_brasil_24h.json` hoje; nenhum número de aeroporto vai ao ar.

## CEMADEN (`cemaden_getJson2_todas_ufs.json`)

Filtro do `gerar_cena.py`: última leitura entre 6 h antes do corte e o corte, acumulado de 24 h válido.

- 797 pluviômetros no filtro; soma de 7.090,19 mm·estação (o `resumo.json` dá 7.189,4 com 813 estações porque inclui leituras fora do filtro).
- Soma por UF: RS 3.982,4 · SP 1.117,34 · SC 476,36 · MA 383,81 · PA 355,8. O RS responde por 56% da soma.
- Maiores leituras de 24 h: Boa Esperança (MG), estação Jardim Alvorada (9312), 108,2 mm, leitura às 05h20 BRT, única acima de 100 mm · Aceguá (RS), estação 17894, 80,2 mm, leitura às 05h10 · Bagé (RS) 71,6 · Camaquã (RS) 69,2 · Pedro Osório (RS) 64,6 · Piratini (RS) 63,4 · Esteio (RS) 62,2.
- 26 estações com 50 mm ou mais; 1 com 100 mm ou mais.
- No ar: Aceguá 80,2 mm, Boa Esperança 108,2 mm, soma 7.090 mm·estação (rotulada "soma dos pluviômetros").

## INMET, avisos (`inmet_avisos_ativos.json`)

Vigentes hoje:

| id | tipo | severidade | validade | municípios | UFs |
|---|---|---|---|---|---|
| 56826 | Onda de Calor | Grande Perigo (vermelho) | 23/12 12h25 a 28/12 18h (segunda) | 2.257 | 17 UFs: GO, MG, CE, BA, PI, SP, PE, ES, AL, PB, MS, MT, MA, RJ, TO, DF, RN |
| 56840 | Tempestade | Perigo (laranja) | 25/12 00h a 23h59 | 80 | RS |
| 56837 | Tempestade | Perigo Potencial | 25/12 00h a 23h59 | 584 | RS 497, SC 87 |
| 56813 | Tempestade | Perigo Potencial | 25/12 00h a 23h59 | 495 | PA, TO, MA, PI, AP, MT |
| 56836 | Tempestade | Perigo Potencial | 25/12 00h a 23h59 | 43 | RO, AM, MT |
| 56851 | Baixa Umidade | Perigo Potencial | 23/12 a 28/12 22h | 927 | 12 UFs |

Riscos do 56840: chuva de 30 a 60 mm/h ou 50 a 100 mm/dia, ventos de 60 a 100 km/h e queda de granizo. Do 56826: temperatura 5 °C acima da média por mais de 5 dias.

Amanhã (26/12): laranja de tempestade 56842 em 66 municípios do RS até 12h; amarelo 56815 em 1.713 municípios do Sul e Sudeste. Ficam na tela do bloco "E hoje?" só o 56840 e o 56837.

## Open-Meteo, 7 dias nas 27 capitais (`previsao7d.json`)

- Soma prevista em 7 dias: 572,5 mm somados (N 259,2 · NE 168,7 · S 111,8 · CO 24,0 · SE 8,8).
- Por dia: sex 63,8 · sáb 81,3 · dom 94,1 · seg 68,3 · ter 60,4 · qua 96,2 · qui 31/12 108,4 (dia mais chuvoso).
- Máxima média das capitais: de 32,0 °C (segunda) a 33,3 °C (sexta e quarta).
- Pico de calor: Cuiabá, 41,2 °C previstos na quinta, 31/12; 39,1 °C hoje.
- Maiores acumulados: Manaus 89,1 mm · Rio Branco 64,8 · Porto Alegre 63,4 · Porto Velho 52,1.
- É soma dos mm das capitais, não lâmina média do país.

## INPE, focos (`inpe_focos_diario_br_20261224.csv`)

- 24/12: 8.320 detecções de todos os satélites, 1.506 do GOES-19 (Pará 810, Roraima 156, Maranhão 143, Ceará 115). Porto de Moz (PA) lidera com 771 detecções.
- Fora do roteiro: rotina de dezembro no Pará, sem fato novo.

## Satélite (`sat/web/`)

- 48 quadros de infravermelho do GOES-19, de 24/12 05h00 a 25/12 05h00 BRT; falta o de 24/12 16h30 BRT (19h30 UTC).
