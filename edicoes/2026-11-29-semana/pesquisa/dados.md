# Fontes dos números e posições

Edição de 29/11/2026. Previsão de 30/11 a 06/12 (segunda a domingo). Tendência de 07 a 14/12 (dias 8–15). Rodada Open-Meteo forecast, opção `best_match`, lida em 29/11/2026, com grade de 1,5°. [Documentação da fonte](https://open-meteo.com/en/docs). Coordenadas na ordem longitude, latitude. Cada valor da grade é pontual. As cores por UF representam o maior acumulado ou temperatura máxima nas amostras do estado, conforme a sequência. UF sem amostra nessa grade conserva a cor base.

| Trecho | Dado de origem | Arquivo bruto |
| --- | --- | --- |
| f1–f2, oeste paulista | Ponto (-52,5; -22,5), 266,1 mm acumulados entre 30/11 e 06/12. Série diária em mm: 9,5; 5,1; 14,8; 6,9; 15,0; 75,4; 139,4. Pico no domingo, 06/12. | `../om/prev15_resumo.json` / `../om/prev15_grade.json` |
| f3, sudoeste de MS | Ponto (-57,0; -21,0), 172,3 mm entre 30/11 e 06/12. Pico de 71,6 mm no sábado, 05/12. | `../om/prev15_grade.json` |
| f4, perto de Itacoatiara, AM | Ponto (-58,5; -3,0), 99,6 mm na quinta, 03/12. O acumulado de 30/11 a 06/12 nesse ponto é 184,2 mm. | `../om/prev15_grade.json` |
| f5, interior do Piauí | Ponto (-42,0; -6,0), 41,8 °C de máxima no domingo, 06/12. | `../om/prev15_grade.json` |
| f6, sul gaúcho | Ponto (-54,0; -31,5), 11,8 °C de mínima na quinta, 03/12. | `../om/prev15_grade.json` |
| f7, interior fluminense | Ponto (-43,5; -22,5), 70,9 km/h de rajada no domingo, 06/12. | `../om/prev15_grade.json` |
| f8, INMET | Aviso 56536 (laranja, acumulado de chuva), de domingo 29/11 às 09h05 até segunda 30/11 às 09h, em áreas de MG e RJ. Aviso 56546 (laranja, tempestade), válido terça 01/12, de 00h a 23h59, em áreas de PR, SC, RS e MS. | `bruto/inmet_avisos_ativos.json` / `bruto/resumo.json` |
| f9–f10, tendência | Dias 8–15: 189,7 mm em Porto Velho, frente a 110,2 mm nos dias 1–7, e 124,1 mm em Belo Horizonte, frente a 41,9 mm nos dias 1–7. Porto Velho depende fortemente do último dia da projeção (133,8 mm em 14/12), de incerteza maior. | `../om/prev15_capitais.json` / `../om/prev15_resumo.json` |

As janelas dos painéis são períodos de previsão. As colunas 3D mostram acumulados pontuais em mm. O satélite serve como fundo cartográfico.
