# Dados conferidos · 07/12/2026

O corte de `bruto/resumo.json` é 05h30 BRT (08h30 UTC) de 07/12. A janela de apuração começa na mesma hora de 06/12. Cada acumulado pluviométrico cobre as 24 h anteriores à leitura indicada.

| Arquivo bruto | Recorte da edição |
|---|---|
| `bruto/cemaden_getJson2_todas_ufs.json` | Nordeste: 194,51 mm em Maragogi (AL), sensor Centro 6558, leitura às 05h20 BRT. Sudeste: 152,8 mm em Rio das Pedras (SP), Centro 8164, às 05h20. O pluviômetro G2-410070701A, 19019, em Alto Piquiri (PR), mediu 127,4 mm às 05h10 e ficou como contexto do Sul. Centro-Oeste: 118 mm em Mundo Novo (MS), Centro 7923, às 04h50. Norte: 79,2 mm em Novo Airão (AM), G2-130320502A, 18192, às 05h10. O mapa usa as sedes municipais. Os valores inteiros do vídeo foram truncados. |
| Mesmo bruto CEMADEN | 27.870,40 mm·estação em 1.990 pluviômetros do tipo 1 com acumulado de 24 h não negativo e leitura nas 6 h anteriores ao corte. Uma leitura por estação. Maiores somas: SP 11.687,38, RS 5.934,40 e PR 3.192,46 mm·estação. O resumo automático inclui outros tipos de estação e dá 29.751,3 mm·estação em 2.131 estações. Itupeva, cuja leitura das 08h50 UTC é posterior ao corte de 08h30 UTC, ficou fora do filtro. |
| `bruto/noaa_metar_brasil_24h.json` | Contexto observado que ficou fora da narração: Cascavel (SBCA), 06/12 às 09h BRT, 40 nós de rajada (74,08 km/h) e trovoada nas proximidades. Foz do Iguaçu (SBFI), 06/12 às 17h30 BRT, 36 nós (66,672 km/h), trovoada com chuva. |
| `bruto/inpe_focos_diario_br_20261206.csv` | 6.476 linhas no dia civil 06/12 UTC. O GOES-19 registrou 1.134 detecções, 344 no Maranhão e 315 no Pará. O mapa agrupa posições em células de 0,05°. O mesmo CSV tem 286 detecções do AQUA_M-T, contagem independente. O arquivo de 07/12 é parcial e fica fora. |
| `bruto/inmet_avisos_ativos.json` | 56616: 623 geocódigos únicos, laranja. 56614: 2.400, amarelo. 56617: 3.087, amarelo para terça-feira. Os polígonos e os horários vêm dos avisos oficiais. |
| `bruto/openmeteo_capitais_3d.json` | São Paulo: 14,6 mm previstos na segunda e 15,5 mm na terça. São previsões para o ponto da capital. |
| `bruto/previsao7d.json` | 882,5 mm somados nos pontos das 27 capitais de 07 a 13/12 (882 no vídeo). Domingo, 13/12, tem a maior soma diária, 172,2 mm. Totais regionais: N 219,3, S 200,9, NE 173,3, SE 148,9 e CO 140,1 mm. O maior pico de máxima é 40,3 °C em Teresina em 07/12. A linha do gráfico usa a média das máximas dos pontos. |
| `../sat/web/ir_tempos.json` | 48 quadros de infravermelho GOES-19, NASA GIBS, de 06/12 às 05h a 07/12 às 05h BRT. A sequência não contém o quadro das 19h30 UTC de 06/12. O fundo Blue Marble estático foi reaproveitado de 06/12. |

A soma dos pluviômetros em mm·estação agrega observações pontuais. A soma prevista agrega chuva em um ponto de cada capital. Nenhuma das duas representa uma lâmina média do Brasil.

As consultas de estações meteorológicas do INMET retornaram HTTP 204 nas 25 tentativas registradas em `bruto/inmet_estacoes_tentativas.json`. Os avisos e os pluviômetros do CEMADEN estavam disponíveis.
