# Previsão do Dia · 24/12/2026 (quinta, véspera de Natal)

Fonte da verdade: `fonte/transcript.txt` (vídeo de previsão enviado em 24/12/2026, manhã). É de HOJE: "hoje" = quinta 24, sexta = 25 (Natal), sábado = 26, domingo = 27. Na tela: "Meteorologia · 24/12/2026". Nunca citar canal, meteorologista nem vídeo.

## Sistema que manda no tempo
- Onda de calor intensa sobre quase todo o Brasil (00:00–00:32): mínimas já altas, dia tão quente quanto ontem ou mais.
- Calor + umidade alta disparam temporais de verão mal distribuídos, à tarde e no início da noite (00:32–00:40; 02:45–02:53).
- No sábado se organiza uma frente fria no centro e extremo sul gaúcho e no Uruguai (03:48–04:00).

## Hoje (24/12)
- Máximas próximas ou acima de 38 a 40 °C em cidades litorâneas e no extremo oeste do Sul, MT, MS, SP, MG, GO e Nordeste (00:00–00:26).
- RS: perto de 40 °C no oeste, sudoeste, noroeste, centro e parte da Grande Porto Alegre (01:52–02:05).
- SC: litoral (Florianópolis, Balneário Camboriú, Joinville, Jaraguá do Sul, Blumenau, Criciúma, Araranguá) e extremo oeste próximos ou acima de 40 °C; demais áreas 35 a 38 °C (02:11–02:39; trecho com palavras cortadas na transcrição, "pr" = "próximo").
- Próximo de 40 °C entre MS, MT, GO, SP, MG, parte da BA, RJ e ES (02:21–02:45).
- Centro ao extremo sul gaúcho: pancadas com trovoadas mais frequentes e organizadas, risco alto de temporais, tempo severo não descartado; ali a temperatura não sobe (01:08–01:40).
- Cuidados citados: muita água, protetor, chapéu; atenção a afogamentos (00:42–00:56).

## Próximos dias
- Sexta 25 e sábado 26: calor na mesma proporção ou mais intenso; sábado é o mais quente (03:06–03:22).
- Sábado 26: maioria das cidades do Sul entre 40 e 42 °C, 43 °C no litoral (mapa do Sul na tela aos 03:29); 44 a 45 °C em áreas do Sudeste e Centro-Oeste (03:22–03:36).
- Sensação térmica de 60 a 70 °C (03:37–03:47; trecho com palavras cortadas, o intervalo "60 a 70" está claro). No roteiro: "pode passar de 60 °C" (ponta conservadora).
- Sábado 26: frente fria traz tormentas e tempo severo ao centro e extremo sul gaúcho e parte do Uruguai; a instabilidade avança para as demais áreas, com nuvens prateleira, chuva, trovoada e ventania (03:48–04:12).
- Domingo 27: temperatura não sobe tanto, ainda quente; não chove do centro ao extremo sul do RS, chove nas outras áreas (04:14–04:25).
- Próxima semana: pancadas com trovoadas mais frequentes e calor predominando (04:25–04:30).
- Sem volumes de chuva na fonte (não há colunas 3D).

## Brutos da coleta usados
- INMET (`pesquisa/bruto/inmet_avisos_ativos.json`): aviso 28966 (id 56826), Onda de Calor, Grande Perigo (vermelho), de 23/12 12h25 a 28/12 18h00, 2.257 municípios em 16 estados + DF: TO, MA, PI, CE, RN, PB, PE, AL, BA, MG, ES, RJ, SP, MS, MT, GO e DF. NÃO inclui RS, SC nem PR: o calor do Sul leva a fonte "Meteorologia".
- Avisos de tempestade de hoje no Sul (28967 e 28973) vencem às 12h e às 15h: não usados.
- GOES-19 IR (`sat/web`): 48 quadros, 23/12 10h00 a 24/12 09h30 (Brasília).
- `previsao7d.json` (capitais, Open-Meteo) não usado: pico de 40,7 °C em Cuiabá é de capital e confundiria com os 45 °C da fonte.

## Gancho
"2.257 cidades em aviso vermelho de onda de calor até segunda" (INMET). Últimos três ganchos: 46 °C no Centro-Oeste (21/12), rajadas de 100 km/h no RS (22/12), Sul pode beirar 40 °C até sábado (23/12). Não repete número nem lugar.
