# eventosextremospub

[![Eventos Extremos](guia/assets/banner.jpg)](https://inematds.github.io/eventosextremospub/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## O que é

O eventosextremospub é um conjunto de scripts que transforma um alerta de tempo severo num vídeo curto vertical (Reels, Shorts, TikTok). Ele baixa os dados de fontes públicas: alertas do INMET com a lista de municípios, imagens do satélite GOES-19 pela NASA e previsão de chuva e vento do Open-Meteo. Depois anima tudo num mapa 3D do Sul do Brasil, com narração e legenda palavra a palavra. É para quem produz conteúdo sobre clima e quer números conferidos, com a fonte na tela, em vez de repostar print de site. Precisa de um computador com placa de vídeo, Node com Playwright, Python, ffmpeg e, para a voz, o projeto cardshorts.

## 📖 Guia de uso

Guia completo (landing + passo a passo): **https://inematds.github.io/eventosextremospub/guia/**

## Detalhes

Vídeos curtos 9:16 sobre **eventos extremos do clima** no estilo "sala de crise": mapa animado com dados reais (alertas por município, satélite, vento, chuva prevista), cada número aparecendo no instante em que é dito, narração com a voz do Nei e avatar.

O projeto tem três partes:

1. **Notícias de fonte segura** (`coleta/`, `fontes-clima.md`): INMET (avisos por município), NASA GIBS / NOAA GOES-19 (satélite), Open-Meteo (previsão em grade), MetSul, Defesa Civil. Cada número leva fonte e horário, e o que já aconteceu fica separado da previsão.
2. **Animação que prende** (`motor/`): deck.gl no Chrome sem janela, quadro a quadro, pela GPU (Vulkan, ~0,1 s por quadro). Recursos:
   - municípios coloridos pelo nível do alerta;
   - colunas 3D;
   - timelapse do infravermelho das tempestades;
   - partículas de vento;
   - rios desenhados aos poucos;
   - pinos de cidade;
   - contadores e legenda palavra a palavra.
3. **Avatar**: Nei pelo estúdio do HeyGen (sem API de geração), no formato 9:16 do explicavideos. `avatar/retempo.py` alinha o mapa à fala do avatar e `motor/compor_avatar.sh` monta.

## Regras de cada vídeo

- O quadro 0 já vem cheio: data **dd/mm/aaaa** e a manchete viral com o número mais forte que tenha fonte (ex.: "ATÉ 300 MM").
- Só números com fonte, e a fonte aparece na tela.
- A fala é no tom do Nei: direta, tratando por "você", pergunta ao espectador ("pra onde você vai?"), preparação prática e o fecho só no inema.club (sem "segue o canal").

## O processo, do início ao fim

🧠 = sessão com o Nei · ⚙️ = script/timer · 🤖 = `claude -p` (assinatura)

Terremoto grande: geração diária às **04:00**, publicação na fila x3 a partir das **06h** (primeiro horário 06:15), sempre com avatar. Alertas sísmicos: checagem a cada 5 min, vídeo com meta de **30 s sem trava de duração**. Horários de Brasília.

Rodadas automáticas (`auto/rodar.sh <dia> <modo>`, timers em `auto/systemd`): Clima 24 h 05:30 · Previsão do Dia 10:00 · Clima do DIA 12:30 · Alerta da semana (próximos 7 dias a partir de amanhã) seg–sáb 14:00 · Clima no Mundo 18:00 · Impacto Sul 21:00 (vídeos do dia do TikTok @temponosul) · Alerta da semana + 15 dias domingo 14:00. Todas publicam no lives10 + Instagram/TikTok eventos.extremos (metritds), só com avatar.

| # | Passo | Comando / o que acontece | Quem |
|---|---|---|---|
| 1 | Timer dispara | `systemctl --user list-timers` → `auto/rodar.sh <dia> <modo>` (uma rodada por vez, trava `auto/.rodando`; datas em `auto/pular.txt` são puladas) | ⚙️ |
| 2 | Fonte | Impacto Sul: `auto/fonte-sul.sh` (vídeos do dia do TikTok @temponosul listados por `auto/tiktok_lista.mjs`, inemavox baixa e transcreve); Previsão: `auto/fonte-previsao.sh` (último vídeo de previsão, legenda do YT → Groq → Whisper); Dia: `auto/boletim.sh`; demais: `coleta/ultimas24h.py` + satélite GIBS | ⚙️ |
| 3 | Roteiro + cena + versão mapa | `claude -p` com `auto/roteiro-<modo>.md` → `falas.json`, `gerar_cena.py`, `video.mp4`, `yt.txt`. Previsão e semana seguem "CHAMADA E TOM FORTES" (gancho = 1 fato, 1 lugar, 1 número, quando). Login vencido → nova tentativa em 5 min | 🤖 |
| 4 | Portões | tom "você", sem "tu"/alívio/"segue o canal", sem a palavra morte, < 3 min (alerta sísmico sem portão de duração) | ⚙️ |
| 5 | Avatar | `auto/avatar.sh` (estúdio HeyGen, assinatura) → `video-avatar.mp4`; falhou → aviso no v3, sem publicação | ⚙️ |
| 6 | YouTube | `yt-pub-x3 enviar-arquivo --canal lives10` (título do `yt.txt` + #Shorts); terremotos recebem horário a partir das 06h | ⚙️ |
| 7 | Bot v3 | vídeo + link + pontos do `yt.txt` | ⚙️ |
| 8 | Instagram + TikTok | fila do x3, destino Eventos Extremos, com o mesmo vídeo e avatar | ⚙️ |
| 9 | git | arquivos leves da edição, autor inematds, push | ⚙️ |
| 10 | Limpeza | `auto/limpa-videos.sh --aplicar` todo dia às 04:40 (timer `limpa-videos`): apaga os `.mp4` das edições com mais de 10 dias (Nei, 09/11/2026); roteiro, dados e o que o git rastreia ficam. Sem `--aplicar` só mostra | ⚙️ |

Desde 09/11/2026 os passos pesados (Whisper local das fontes, voz local, retempo, render do mapa e do avatar, prévia) passam pela vaga da máquina (`motor/vaga.sh` → `~/projetos/wifi/scripts/fila-vaga`, no lugar do `.render.lock` quando a fila existe; saída 75 = máquina ocupada, avisa e sai) e cada rodada grava início e fim no placar (`~/projetos/wifi/scripts/rodada hoje`).

## Uso (uma edição)

```bash
geo/baixar.sh && python3 motor/prep_geo.py                       # base geográfica (1 vez)
E=edicoes/2026-10-09-alerta-sul
python3 coleta/inmet_avisos.py $E                                 # alertas por município
python3 coleta/satelite_gibs.py $E --base 2026-10-08T18:00 --de 2026-10-08T12:00 --ate 2026-10-09T05:00
python3 coleta/openmeteo.py $E --dia 2026-10-09                   # chuva 7 dias + vento
# escreva $E/falas.json (as falas) e $E/base.md (a pesquisa)
python3 $E/narrar.py                                              # voz do Nei, conferida por transcrição
python3 $E/gerar_cena.py                                          # linha do tempo → cena.js
node motor/render.mjs $E --quadros 0,10,30                        # prévia de quadros
motor/montar.sh $E $E/video.mp4                                   # vídeo final
```

Outra região: `python3 motor/prep_geo.py --regiao nne` gera `motor/geo-nne.js` (Norte + Nordeste) e `--regiao br` gera `motor/geo-br.js` (Pacífico + Brasil, só estados, pintados por `estados` na cena); qualquer camada do GIBS sai com `coleta/gibs_camada.py`; a coleta usa `inmet_avisos.py --ufs ... --nome alertas_nne.json`, `satelite_gibs.py --bbox ...` (sem `--de/--ate` baixa só a base) e `openmeteo_calor.py` (máxima, umidade e chuva); o render recebe `GEO=geo-nne.js`.

A voz usa o motor do [cardshorts](https://github.com/inematds/cardshorts) (Chatterbox + Whisper locais).

## Edições

| Data | Edição | O que mostra |
|---|---|---|
| 01/12/2026 | `edicoes/2026-12-01-terremotos` (piloto Terremoto grande, `motor-sismo/`, `GEO=geo-mundo.js`; aprovado, x3 4186 às 06:15) | USGS: 289 tremores em 24 h, M7,4 nas Aleutas com alerta de tsunami, 80 réplicas, M6,8 em Chiapas a 138 km, corte com profundidade real, ShakeMap, 2,4 milhões em tremor leve a moderado (PAGER), ranking da semana |
| 09/10/2026 | `edicoes/2026-10-09-alerta-sul` (com e sem avatar; YouTube lives10) | 529 cidades em vermelho (INMET), rajada de 109 km/h, 113 mm em São Borja, mapa do fim de semana, até 204 mm em 7 dias (Open-Meteo) |
| 09/10/2026 | `edicoes/2026-10-09-alerta-norte-nordeste` (voz dinâmica; `GEO=geo-nne.js`) | 1.210 cidades em alerta de ar seco (474 em laranja, até 12%), até 41,7 °C no PI (Open-Meteo), 1.731 focos num dia (INPE), Rio Negro −5,21 m, tempestade em AC/RO/AM, pico até dezembro (El Niño), gatilho de comentário |
| 09/10/2026 | `edicoes/2026-10-09-el-nino` (explicativo para leigos; `GEO=geo-br.js`, só estados; mar quente da NASA) | El Niño "não é piada": 83% de chance de ser o mais forte desde 1950 (NOAA), mar perto do Peru +5,3 °C, seca no Norte/Nordeste e chuva no Sul (Painel El Niño nº 4), pico até dezembro, o que fazer (CEP por mensagem para 40199) | NOAA/CPC, NASA GIBS (GHRSST MUR), Painel El Niño (INMET, INPE, ANA, Cemaden, SGB, Sedec, Censipam) |

Licença MIT. Dados de terceiros seguem as licenças das fontes (INMET, NASA/NOAA, Open-Meteo, IBGE, Natural Earth).

### Resultado da fila e alertas

A entrega ao x3 fica pendente no placar, sem alerta de erro. `clima-publicacoes.timer` roda a cada minuto: consulta somente o banco local, confirma a URL quando publicado e registra falha apenas em `erro`, `conferir` ou `ignorado`. Espera, envio, pausa e tentativas automáticas continuam pendentes. Não reenvia arquivos nem chama APIs. Instalação: copiar `auto/systemd/clima-publicacoes.*` para `~/.config/systemd/user/`, executar `systemctl --user daemon-reload` e `systemctl --user enable --now clima-publicacoes.timer`. O painel v3 3.37.18 ou superior aceita as retificações sem duplicar rodadas.

## Terremoto grande: rotina e alertas

Aprovação de 01/12/2026 registrada em `edicoes/2026-12-01-terremotos/APROVADO_PUBLICACAO.md`.

1. ⚙️ `clima-terremotos.timer` → `auto/rodar.sh <dia> terremotos`, diariamente às 04h.
2. ⚙️ `auto/sismos.py --coletar <edição>/pesquisa/bruto` baixa USGS 24h, semana e significativos do mês.
3. 🤖 Etapas `roteiro_terremotos` e `roteiro_sismo-alerta` em `auto/ia.yaml`, assinatura, seguem `auto/roteiro-terremotos.md`. Motor próprio `motor-sismo`, mapa `geo-mundo.js`; panorama diário e alerta de um evento são distintos.
4. ⚙️ Avatar do Nei pelo estúdio HeyGen e composição pelo fluxo existente.
5. ⚙️ `auto/sismos.py --quando` escolhe o próximo horário entre 06:15 e 21:15. Fila x3 no lives10 e Instagram/TikTok Eventos Extremos. Edição já no x3 não é regenerada.
6. ⚙️ `clima-sismo-alertas.timer` → `auto/sismos.py --vigiar`, a cada 5 min após a consulta anterior. Dispara para evento nas últimas 2h com M≥6,5, flag tsunami ou PAGER laranja/vermelho, inclusive escalada. Flag tsunami exige confirmação do alerta no NOAA antes de narrar. Primeira consulta apenas registra o histórico. Falha não consome o evento; nova tentativa após 30 min, reaproveitando a edição.
**Um terremoto por dia (Nei, 08/12/2026):** só sai um vídeo de Terremoto grande por dia. Se o diário das 04h já começou, o alerta do dia não vira vídeo (o evento fica registrado e entra no diário seguinte). Se um alerta já entrou na fila antes das 04h, o diário do dia não sai (`auto/sismos.py --alerta-do-dia <dia>`).

**Só sai com novidade (Nei, 09/12/2026):** depois da coleta, `auto/sismos.py --pauta <edição>` grava `pesquisa/pauta.json` com os eventos de magnitude ≥ 6,0 (na América do Sul ≥ 5,0) ou PAGER amarelo+ ocorridos depois da coleta do último Terremoto grande publicado (alertas já publicados não contam). Sem nenhum, o diário não sai e o v3 recebe o aviso "sem terremoto novo relevante". O roteirista lê os `falas.json` anteriores, não repete fato já dito e grava `SEM_PAUTA.txt` se não houver novidade real. `SISMO_FORCAR=1` ignora a trava.

7. 🧠 `python3 -m unittest discover -s auto -p test_sismos.py` verifica horários, repetição, escalada, simulação e retomada sem consumir alertas que falharam. `python3 auto/sismos.py --vigiar --dry-run` confere o feed sem gerar vídeo.

Instalação: copiar `auto/systemd/clima-terremotos.*` e `clima-sismo-alertas.*` para `~/.config/systemd/user/`, rodar `systemctl --user daemon-reload` e `systemctl --user enable --now clima-terremotos.timer clima-sismo-alertas.timer`. Estado local em `auto/sismos-estado.json`, fora do git. A geração e a publicação podem atrasar conforme as filas existentes; a aprovação não depende de nova confirmação diária.
