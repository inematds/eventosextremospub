# Dados conferidos | 12/12/2026

Janela de referência de `bruto/resumo.json`: 11/12 08h30 UTC até 12/12 08h30 UTC (05h30 BRT). As medições individuais de 24 h terminam no horário de cada estação.

## Observações

| Área | Dado usado | Origem e conferência |
|---|---|---|
| Sul | 88,8 mm em 24 h em Doutor Pedrinho (SC) | `bruto/cemaden_getJson2_todas_ufs.json`, pluviômetro 17644 / G2-420515902A, leitura de 12/12 às 05h10 BRT. |
| Centro-Oeste | 87,4 mm em 24 h em Itaquiraí (MS) | Mesmo bruto, estação 7920 / Centro, leitura de 12/12 às 05h30 BRT. |
| Sudeste | Rajada de 81 km/h durante trovoada em Pirassununga (SP) | `bruto/noaa_metar_brasil_24h.json` e `bruto/resumo.json`: SBYS, 11/12 às 18h04 BRT. METAR 112104Z, rajada de 44 nós (81,488 km/h), código +TSRA. |
| Nordeste | 38 °C no aeroporto de Paulo Afonso (BA) | Mesmo bruto NOAA/METAR: SBUF, 11/12 às 16h00 BRT. |
| Norte e Brasil | 645 registros no Pará e 2.835 no Brasil | `bruto/inpe_focos_diario_br_20261211.csv`. Contagem de linhas GOES-19 do dia 11/12 em UTC. O mapa agrega pontos em células para legibilidade. Detecções podem corresponder ao mesmo evento em instantes diferentes. |
| Brasil | Soma dos pluviômetros: 16.421,22 mm·estação em 1.801 sensores | Bruto CEMADEN: tipo 1, acumulado de 24 h não negativo, leitura com até 6 h de idade no corte (limite inferior exclusivo, superior inclusivo), um registro por ID. Maiores somas: SP 6.476,57, SC 2.320,02 e MG 2.181,51 mm·estação. O painel exibe inteiros por truncamento. |
| Satélite | 49 quadros IR em 24 h, de 11/12 05h a 12/12 05h BRT | `../sat/web/ir_tempos.json` e JPEGs do GOES-19 via NASA GIBS. A base geocolor usa o recorte -76,-35,-33,7. O fundo Blue Marble estático vem da edição modelo. |

O resumo do coletor, com tipos adicionais e janela inferior mais ampla, soma 20.973,5 mm·estação. Inclui um registro de tipo 5 com 3.034,2 mm em Pedro Alexandre (BA), excluído pelo recorte de pluviômetros tipo 1. mm·estação é uma soma de leituras e depende da cobertura da rede.

## Avisos e previsão

- `bruto/inmet_avisos_ativos.json`: no sábado, IDs 56675 (laranja, 1.094), 56668 (amarelo, 2.724), 56663 (vermelho de calor, 147) e 56678 (baixa umidade, 985, início às 10h, posterior ao corte). Domingo: 56671 (laranja, 769) e 56670 (amarelo, 2.862). Cada contagem deduplica geocódigos dentro do aviso. Áreas de avisos podem se sobrepor.
- `bruto/openmeteo_capitais_3d.json` e `bruto/resumo.json`: São Paulo tem previsão de 12,2 mm no sábado. Curitiba tem previsão de 5,2 mm no sábado e 7,6 mm no domingo.
- `bruto/previsao7d.json`: soma das previsões nas 27 capitais é 823,1 mm entre 12 e 18/12. Norte 197,2, Nordeste 120,4, Centro-Oeste 173,5, Sudeste 173,2 e Sul 158,8 mm somados. Quarta (16/12) tem a maior soma diária, 164,9 mm. Pico das máximas: Teresina, 39,6 °C na quinta (17/12). A linha do gráfico apresenta a média das máximas das capitais a cada dia. Barras e linha representam previsão desde sábado.
- A soma medida em pluviômetros e a soma prevista em capitais usam conjuntos, janelas, métodos e unidades de agregação distintos. Cada valor recebe seu próprio rótulo.

## Limites da coleta

- INMET estações: 25 respostas HTTP 204, registradas em `bruto/inmet_estacoes_tentativas.json`. Chuva e vento foram apurados via CEMADEN e NOAA/METAR, respectivamente.
- As páginas dos avisos do INMET abertas via web retornaram o invólucro JavaScript. A edição usou o JSON bruto oficial previamente coletado.
