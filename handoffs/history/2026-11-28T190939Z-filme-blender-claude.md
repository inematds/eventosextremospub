# Handoff — 2026-11-28 — filme-blender-claude: correções do Nei (rodas sem eixo; estilos sem vídeo)

## Projeto e escopo
Kit `~/projetos/filme-blender-claude` (inematds/filme-blender-claude, guia PT/EN/ES, já no portal). Sessão aberta em ~/projetos/eventosextremospub. O Nei criticou: "o vídeo que ele fez, as rodas não têm o eixo e aí ficam no ar; os estilos não tinham vídeo, só imagem e prompt".

## Objetivo atual
1) Prova do robô com eixo, rodas no chão e girando, sem derrapar → novo `prova/robo-prova.mp4` e cópias no guia. 2) Um clipe animado por estilo no atlas (piloto de 2–3 antes dos 14).

## Estado aceito
- [confirmed] eixo, suportes, rodas com raios girando, rumo −97° sem derrapar e pivô para a câmera — arquivo: ~/projetos/filme-blender-claude/exemplos/robo_prova.py (folha de teste /tmp/claude-1000/robo2/folha.jpg)
- [confirmed] crítica registrada — arquivo: ~/projetos/wifi/revisor-falhas.md
- [confirmed] os vídeos lives4 16:9 e 9:16 FALHARAM no QA de apelo (6/10) e não foram publicados — arquivo: ~/projetos/output/explica-m787D6i0hbU-l4/CONTINUAR.resultado

## Proposto / tentado, não confirmado
- [unverified] clipes de estilo em three.js, renderizados por playwright (como motor/render.mjs), com harness e three.js fixado dentro do kit; sem texto no clipe; JPG como pôster e play só quando visível
- [?] a leitura de "estilos não tinham vídeo" = crítica ao nosso guia (a página do futurepedia diz que tem clipe de cada estilo)

## Decisões
- manter 740 s em prova/medida.json (falado no avatar e no post); re-render entra como 2ª medida rotulada
- refazer os vídeos lives4 depois, usando o robô novo e os clipes de estilo (o QA pediu demo do Blender mais variada)

## Não fazer (restrições e travas)
- nunca digitar senha do futurepedia; 37 estilos dependem do login do Nei — dito pelo usuário, ~/projetos/wifi/LIMITES.md
- imagens só pelo Codex; commits autor inematds; nada apagado no Telegram — ~/.claude/CLAUDE.md
- não usar pkill -f (hook barra); matar por PID

## Arquivos alterados
- ~/projetos/filme-blender-claude/exemplos/robo_prova.py — eixo, raios, rumo, opção --quadro
- Fora do projeto: ~/projetos/wifi/revisor-falhas.md — crítica do Nei

## Memória e regras duráveis tocadas
- nenhuma nesta etapa

## Verificação
- Rodado: blender still em 5 quadros (1, 25, 45, 62, 90) → robô de lado com raios girando, depois de frente
- Não rodado: animação completa (em andamento)

## Estado em execução
- Processos em segundo plano: task bh6xsihrh = /tmp/claude-1000/robo2/render.sh (blender 96 quadros 1280x720, ~12 min; saída /tmp/claude-1000/robo2/robo-prova.mp4 e tempo.txt); matar: pgrep -af "blender -b" e kill <pid>
- Servidores / portas: nenhum
- Worktrees / branches abertos: nenhum

## Perguntas abertas e adiados
- Aberta: login no futurepedia para os 37 estilos
- Adiado: refazer vídeos lives4 com o material novo

## Pela metade
- render da prova — falta: copiar para prova/ e guia/assets (robo-prova.mp4, robo-topo.mp4, robo-prova-capa.jpg), medida 2 em prova/medida.json, commit e push
- clipes de estilo — falta tudo (piloto primeiro)

## Próxima ação exata
Montar o harness three.js no kit e o piloto de 3 clipes (low-poly, massinha, vidro), conferir quadros contra ESTILOS.md; depois os 14, guia nas 3 línguas, revisor novo, VERSION 0.2.0, push.

## Mapa de retomada
- ~/projetos/filme-blender-claude/exemplos/robo_prova.py — prova corrigida
- ~/projetos/filme-blender-claude/ESTILOS.md — receitas dos 14 estilos
- ~/projetos/filme-blender-claude/guia/index.html — atlas a receber os clipes
- ~/projetos/output/explica-m787D6i0hbU-l4/CONTINUAR.resultado — por que os vídeos falharam

## Perguntas-teste
1. Qual é a tarefa atual e o critério de pronto? → prova com eixo + clipe por estilo no atlas — fonte: só nesta conversa — chave: `eixo`
2. Qual foi a última decisão e por quê? → manter 740 s e acrescentar 2ª medida, porque o número está no avatar — fonte: só nesta conversa — chave: `740`
3. O que não pode mudar? → não digitar senha do futurepedia — fonte: ~/projetos/wifi/LIMITES.md — chave: `senha`
4. O que está pela metade? → render da prova (task bh6xsihrh) — fonte: só nesta conversa — chave: `bh6xsihrh`
5. Qual é a próxima ação? → piloto de 3 clipes three.js; push não precisa de aprovação extra (kit próprio) — fonte: só nesta conversa — chave: `piloto`

## Checagem de compartilhamento
- Sem segredos, tokens, cookies ou dados pessoais: sim


<!-- handoff-estado:inicio -->
## Estado gravado pelo script (não editar)

Gravado por handoff-grava.py no momento do handoff. `--conferir` compara com o projeto agora.

- commit: e211ad7e17aeaa355882ec0e0bd1c48d84d9a3f9 · branch: main
- arquivos sujos fora de handoffs/: 41322 (lista cortada)
- `"edicoes/2026-10-23-mundo-7d/pesquisa/bruto/gn_DANA_Adam_v\303\255ctimas.xml"` · sha256:apagado · sujo
- `"edicoes/2026-10-23-mundo-7d/pesquisa/bruto/gn_temp\303\252te_Austen.xml"` · sha256:apagado · sujo
- `"edicoes/2026-10-24-mundo-7d/pesquisa/bruto/gn_temp\303\252te_Austen.xml"` · sha256:apagado · sujo
- `"edicoes/2026-10-25-mundo-7d/pesquisa/bruto/gn_temp\303\252te_Austen.xml"` · sha256:apagado · sujo
- `"edicoes/2026-11-06-mundo-7d/pesquisa/bruto/gn_Ecuador_r\303\255os_desbordados.xml"` · sha256:apagado · sujo
- `"edicoes/2026-11-07-mundo-7d/pesquisa/bruto/gn_Ecuador_r\303\255os_desbordados.xml"` · sha256:apagado · sujo
- `"edicoes/2026-11-08-mundo-7d/pesquisa/bruto/gn_Ecuador_r\303\255os_desbordados.xml"` · sha256:apagado · sujo
- `"edicoes/2026-11-15-semana/pesquisa/quadros/legenda-mil\303\255metros.jpg"` · sha256:apagado · sujo
- `"edicoes/2026-11-15-semana/pesquisa/quadros/legenda-quil\303\264metros.jpg"` · sha256:apagado · sujo
- `"edicoes/2026-11-25-mundo-7d/quadros/pino-sul-da-tail\303\242ndia.png"` · sha256:apagado · sujo
- `FALHAS.md` · sha256:2e402de36e86 · sujo
- `auto/ia.yaml.antes-claude-20261124` · sha256:a348d65c5aa5 · sujo
- `auto/ia.yaml.antes-claude-20261124.antes-niveis-20261124` · sha256:85911659fa09 · sujo
- `auto/ia.yaml.antes-niveis-20261124` · sha256:a44765223c51 · sujo
- `auto/ia_motor.py.antes-niveis-20261124` · sha256:de4a441507cb · sujo
- `auto/previsao-usados.txt` · sha256:f0812a5161f4 · sujo
- `auto/roteiro-semana.md` · sha256:e453440e4ede · sujo
- `auto/roteiro-sul.md` · sha256:a30f4d1006d0 · sujo
- `edicoes/2026-10-09-alerta-norte-nordeste/video-avatar.mp4.envio-v3.json` · sha256:d3fec43b751f · sujo
- `edicoes/2026-10-09-alerta-norte-nordeste/video.mp4.envio-v3.json` · sha256:356bde79342d · sujo
- `edicoes/2026-10-09-el-nino/avatar/foto.jpg` · sha256:4a387696d84d · sujo
- `edicoes/2026-10-09-el-nino/fonte/painel-el-nino-4.pdf` · sha256:8058947c242b · sujo
- `edicoes/2026-10-09-el-nino/previa-16x9.mp4.envio-v3.json` · sha256:152d7f71b582 · sujo
- `edicoes/2026-10-09-el-nino/previa.mp4.envio-v3.json` · sha256:c99530b92148 · sujo
- `edicoes/2026-10-09-el-nino/sat/web/anomalia.png` · sha256:87c7e4f6737b · sujo
- `edicoes/2026-10-09-el-nino/video-avatar.mp4.envio-v3.json` · sha256:74c69c4a617b · sujo
- `edicoes/2026-10-10-el-nino-explicado/avatar/video_id.txt` · sha256:7bd8bef1f42e · sujo
- `edicoes/2026-10-10-el-nino-explicado/sat/web/anomalia.png` · sha256:3cf05867665b · sujo
- `edicoes/2026-10-10-el-nino-explicado/video-avatar-bot.mp4.envio-v3.json` · sha256:c222bf494599 · sujo
- `edicoes/2026-10-10-ultimas-24h/sat/web/ir_tempos.json` · sha256:0093b9fbcc3b · sujo
- `edicoes/2026-10-10-ultimas-24h/video-avatar.mp4.envio-v3.json` · sha256:93d5275dc291 · sujo
- `edicoes/2026-10-10-ultimas-24h/video.mp4.envio-v3.json` · sha256:3b73ea0d4b44 · sujo
- `edicoes/2026-10-11-semana/om/prev15_capitais.json` · sha256:de2d6ea61b90 · sujo
- `edicoes/2026-10-11-semana/om/prev15_grade.json` · sha256:a12abf1c36ec · sujo
- `edicoes/2026-10-11-semana/pesquisa/bruto/cemaden_getJson2_todas_ufs.json` · sha256:024651b3971b · sujo
- `edicoes/2026-10-11-semana/pesquisa/bruto/inmet_avisos_ativos.json` · sha256:70740ae45e49 · sujo
- `edicoes/2026-10-11-semana/pesquisa/bruto/inmet_estacoes_tentativas.json` · sha256:8139abb88947 · sujo
- `edicoes/2026-10-11-semana/pesquisa/bruto/noaa_metar_brasil_24h.json` · sha256:ed0d7c1f0a1f · sujo
- `edicoes/2026-10-11-semana/pesquisa/bruto/openmeteo_capitais_3d.json` · sha256:06611266fcbb · sujo
- `edicoes/2026-10-11-semana/sat/web/ir_tempos.json` · sha256:e5c7c26860b8 · sujo
- `edicoes/2026-10-11-semana/video-avatar.mp4.envio-v3.json` · sha256:2735f7759277 · sujo
- `edicoes/2026-10-11-ultimas-24h/pesquisa/bruto/cemaden_getJson2_todas_ufs.json` · sha256:b14ba84c80c4 · sujo
- `edicoes/2026-10-11-ultimas-24h/pesquisa/bruto/inmet_avisos_ativos.json` · sha256:7a36901321eb · sujo
- `edicoes/2026-10-11-ultimas-24h/pesquisa/bruto/inmet_estacoes_tentativas.json` · sha256:b33519abe086 · sujo
- `edicoes/2026-10-11-ultimas-24h/pesquisa/bruto/noaa_metar_brasil_24h.json` · sha256:d4d660256cf4 · sujo
- `edicoes/2026-10-11-ultimas-24h/pesquisa/bruto/openmeteo_capitais_3d.json` · sha256:d5c28f4d9663 · sujo
- `edicoes/2026-10-11-ultimas-24h/sat/web/ir_tempos.json` · sha256:9898057fe396 · sujo
- `edicoes/2026-10-11-ultimas-24h/video-avatar.mp4.envio-v3.json` · sha256:ebbd75b5e6b0 · sujo
- `edicoes/2026-10-12-amazonia-mundo/AVATAR-STATUS.txt` · sha256:58973896896b · sujo
- `edicoes/2026-10-12-amazonia-mundo/avatar/APROVADO_HEYGEN` · sha256:f5f47743b1d3 · sujo
- `edicoes/2026-10-12-amazonia-mundo/avatar/video_id.txt` · sha256:8d2b0205a515 · sujo
- `edicoes/2026-10-12-amazonia-mundo/video-avatar-bot.mp4.envio-v3.json` · sha256:3c7806a71744 · sujo
- `edicoes/2026-10-12-amazonia-mundo/video-bot.mp4.envio-v3.json` · sha256:005b1a70c6df · sujo
- `edicoes/2026-10-12-amazonia-reel/avatar/APROVADO_HEYGEN` · sha256:f5f47743b1d3 · sujo
- `edicoes/2026-10-12-amazonia-reel/avatar/video_id.txt` · sha256:fb51897b4973 · sujo
- `edicoes/2026-10-12-amazonia-reel/video-avatar.mp4.envio-v3.json` · sha256:06e8b61ab915 · sujo
- `edicoes/2026-10-12-amazonia-reel/video.mp4.envio-v3.json` · sha256:a9e6d3e9b0fa · sujo
- `edicoes/2026-10-12-mundo-clima/AVATAR-STATUS.txt` · sha256:f73b37dbbcd3 · sujo
- `edicoes/2026-10-12-mundo-clima/avatar/APROVADO_HEYGEN` · sha256:f5f47743b1d3 · sujo
- `edicoes/2026-10-12-mundo-clima/avatar/fala.txt` · sha256:f8371ab6656c · sujo
- `edicoes/2026-10-12-mundo-clima/avatar/tempos.json` · sha256:45957a78d8ba · sujo
- `edicoes/2026-10-12-mundo-clima/avatar/video_id.txt` · sha256:2e18a64b6eee · sujo
- `edicoes/2026-10-12-mundo-clima/sat/web/anomalia.png` · sha256:93a6cd64b51a · sujo
- `edicoes/2026-10-12-mundo-clima/video-avatar-bot.mp4.envio-v3.json` · sha256:605d104a4328 · sujo
- `edicoes/2026-10-12-ultimas-24h/pesquisa/bruto/cemaden_getJson2_todas_ufs.json` · sha256:cc4897ad649e · sujo
- `edicoes/2026-10-12-ultimas-24h/pesquisa/bruto/inmet_avisos_ativos.json` · sha256:28bd35263839 · sujo
- `edicoes/2026-10-12-ultimas-24h/pesquisa/bruto/inmet_estacoes_tentativas.json` · sha256:7b901359f016 · sujo
- `edicoes/2026-10-12-ultimas-24h/pesquisa/bruto/noaa_metar_brasil_24h.json` · sha256:0748fabcb069 · sujo
- `edicoes/2026-10-12-ultimas-24h/pesquisa/bruto/openmeteo_capitais_3d.json` · sha256:a9d4ee964f96 · sujo
- `edicoes/2026-10-12-ultimas-24h/sat/web/ir_tempos.json` · sha256:848644d2d9b0 · sujo
- `edicoes/2026-10-12-ultimas-24h/video-avatar.mp4.envio-v3.json` · sha256:7600d935ee46 · sujo
- `edicoes/2026-10-13-24h-foto/avatar/APROVADO_HEYGEN` · sha256:f5f47743b1d3 · sujo
- `edicoes/2026-10-13-24h-foto/avatar/fala.txt` · sha256:35f7d5d5085f · sujo
- `edicoes/2026-10-13-24h-foto/avatar/retempo.py` · sha256:41e4acfe252f · sujo
- `edicoes/2026-10-13-24h-foto/avatar/tempos.json` · sha256:e756e0286f71 · sujo
- `edicoes/2026-10-13-24h-foto/avatar/video_id.txt` · sha256:8846c538f621 · sujo
- `edicoes/2026-10-13-24h-foto/falas.json` · sha256:bd7cacaca636 · sujo
- `edicoes/2026-10-13-24h-foto/gerar_cena.py` · sha256:a628ff9fa682 · sujo
- `edicoes/2026-10-13-24h-foto/narrar.py` · sha256:b2dc0ad38dc1 · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/bruto/cemaden_getJson2_todas_ufs.json` · sha256:8d45b4a93ef9 · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/bruto/inmet_avisos_ativos.json` · sha256:73ddac0caa79 · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/bruto/inmet_estacoes_tentativas.json` · sha256:802a051b6c1e · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/bruto/noaa_metar_brasil_24h.json` · sha256:47173b7139ce · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/bruto/openmeteo_capitais_3d.json` · sha256:36bf59ffe2e2 · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/bruto/previsao7d.json` · sha256:a6412fc8a1cb · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/bruto/resumo.json` · sha256:474fd69f9176 · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/dados.md` · sha256:508e8bad69eb · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/noticias.md` · sha256:b71c6c80d7af · sujo
- `edicoes/2026-10-13-24h-foto/pesquisa/proposta.md` · sha256:0bccc7e17577 · sujo
- `edicoes/2026-10-13-24h-foto/previa/avatar/foto.png` · sha256:b73f7ef0c365 · sujo
- `edicoes/2026-10-13-24h-foto/previa/avatar/tempos.json` · sha256:716d08429e04 · sujo
- `edicoes/2026-10-13-24h-foto/previa/cena.js` · sha256:d230ba23e43c · sujo
- `edicoes/2026-10-13-24h-foto/previa/gerar_cena.py` · sha256:a628ff9fa682 · sujo
- `edicoes/2026-10-13-24h-foto/sat/web/ir_tempos.json` · sha256:a3a07cc5dacf · sujo
- `edicoes/2026-10-13-24h-foto/tempos.json` · sha256:716d08429e04 · sujo
- `edicoes/2026-10-13-24h-foto/video-avatar.mp4.envio-v3.json` · sha256:02f8c7e17e1d · sujo
- `edicoes/2026-10-13-24h-foto/video-previa.mp4.envio-v3.json` · sha256:b21b24b100e3 · sujo
- `edicoes/2026-10-13-24h-foto/yt.txt` · sha256:91f6e04c661d · sujo
- `edicoes/2026-10-13-clima-do-dia/REFAZER-VISUAL.md` · sha256:76732fdd5557 · sujo
- `edicoes/2026-10-13-clima-do-dia/VISUAL-OK.txt` · sha256:8ae3d17ddc35 · sujo
- `edicoes/2026-10-13-clima-do-dia/avatar/APROVADO_HEYGEN` · sha256:f5f47743b1d3 · sujo
- `edicoes/2026-10-13-clima-do-dia/avatar/fala.txt` · sha256:aeb87eaedf74 · sujo
- `edicoes/2026-10-13-clima-do-dia/avatar/retempo.py` · sha256:8012bc9d48db · sujo
- `edicoes/2026-10-13-clima-do-dia/avatar/tempos.json` · sha256:81a3924aa399 · sujo
- `edicoes/2026-10-13-clima-do-dia/avatar/video_id.txt` · sha256:745189a6ee43 · sujo
- `edicoes/2026-10-13-clima-do-dia/capa-dia/LIMITES.md` · sha256:bdbf1caf92e5 · sujo
- `edicoes/2026-10-13-clima-do-dia/capa-dia/abertura.png` · sha256:21c07d0154ae · sujo
- `edicoes/2026-10-13-clima-do-dia/capa-dia/granizo.png` · sha256:95549d1f976a · sujo
- `edicoes/2026-10-13-clima-do-dia/coleta_colunas.py` · sha256:eea4295ead46 · sujo
- `edicoes/2026-10-13-clima-do-dia/dub_work/audio.wav` · sha256:35cfaf1576bc · sujo
- `edicoes/2026-10-13-clima-do-dia/dub_work/checkpoint.json` · sha256:abde5e7b34ef · sujo
- `edicoes/2026-10-13-clima-do-dia/dub_work/whisper_gpu_result.json` · sha256:734e3ec2f652 · sujo
- `edicoes/2026-10-13-clima-do-dia/fonte/transcript.json` · sha256:b08e4adba833 · sujo
- `edicoes/2026-10-13-clima-do-dia/fonte/transcript.srt` · sha256:dfe4f8b8db34 · sujo
- `edicoes/2026-10-13-clima-do-dia/fonte/transcript.txt` · sha256:57bb75176895 · sujo
- `edicoes/2026-10-13-clima-do-dia/fonte/transcript_summary.json` · sha256:a1a31002e897 · sujo
- `edicoes/2026-10-13-clima-do-dia/gerar_cena.v1.py` · sha256:f22d34263f8c · sujo
- `edicoes/2026-10-13-clima-do-dia/narrar.py` · sha256:b2dc0ad38dc1 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/boletim.md` · sha256:b8fcc50116d7 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/cemaden_getJson2_todas_ufs.json` · sha256:ea604d7b7891 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/colunas_sul_16d.json` · sha256:805795a5bba5 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/inmet_avisos_ativos.json` · sha256:73ddac0caa79 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/inmet_estacoes_tentativas.json` · sha256:ed0f6b0eb2e1 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/noaa_metar_brasil_24h.json` · sha256:d84b7bd78035 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/openmeteo_capitais_3d.json` · sha256:7a886f5f4547 · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/previsao7d.json` · sha256:a6412fc8a1cb · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/bruto/resumo.json` · sha256:4c3e311968cd · sujo
- `edicoes/2026-10-13-clima-do-dia/pesquisa/proposta.md` · sha256:14b81c105bc4 · sujo
- `edicoes/2026-10-13-clima-do-dia/previa/avatar/foto.png` · sha256:b73f7ef0c365 · sujo
- `edicoes/2026-10-13-clima-do-dia/previa/avatar/tempos.json` · sha256:f333b9b530fc · sujo
- `edicoes/2026-10-13-clima-do-dia/previa/cena.js` · sha256:f477d8b8a95e · sujo
- `edicoes/2026-10-13-clima-do-dia/previa/gerar_cena.py` · sha256:f22d34263f8c · sujo
- `edicoes/2026-10-13-clima-do-dia/refazer-visual.sh` · sha256:4a952f0a007d · sujo
- `edicoes/2026-10-13-clima-do-dia/sat/web/anomalia.png` · sha256:37a492aa6cab · sujo
- `edicoes/2026-10-13-clima-do-dia/sat/web/ir_tempos.json` · sha256:fa8e52f6c9bd · sujo
- `edicoes/2026-10-13-clima-do-dia/tempos.json` · sha256:f333b9b530fc · sujo
- `edicoes/2026-10-13-clima-do-dia/video-avatar.mp4.envio-v3.json` · sha256:3a758fdd1171 · sujo
- `edicoes/2026-10-13-clima-do-dia/video-previa.mp4.envio-v3.json` · sha256:5f9a8b87ce66 · sujo
- `edicoes/2026-10-13-mundo-7d/avatar/APROVADO_HEYGEN` · sha256:f5f47743b1d3 · sujo
- `edicoes/2026-10-13-mundo-7d/avatar/retempo.py` · sha256:8012bc9d48db · sujo
- `edicoes/2026-10-13-mundo-7d/avatar/tempos-original.json` · sha256:49e2c64aef94 · sujo
- `edicoes/2026-10-13-mundo-7d/avatar/video_id.txt` · sha256:5156f7e0f4d9 · sujo
- `edicoes/2026-10-13-mundo-7d/falas-original.json` · sha256:57e3ddd50803 · sujo
- `edicoes/2026-10-13-mundo-7d/gerar_cena-original.py` · sha256:88d67f202d93 · sujo
- `edicoes/2026-10-13-mundo-7d/narrar.py` · sha256:589de45d4fd8 · sujo
- `edicoes/2026-10-13-mundo-7d/pesquisa/noticias.md` · sha256:76e7fc608c15 · sujo
- `edicoes/2026-10-13-mundo-7d/pesquisa/proposta.md` · sha256:dd12796b350c · sujo
- `edicoes/2026-10-13-mundo-7d/previa/.mapa.html` · sha256:f607bc88a497 · sujo
- `edicoes/2026-10-13-mundo-7d/previa/avatar/foto.png` · sha256:f00259b33535 · sujo
- `edicoes/2026-10-13-mundo-7d/previa/avatar/tempos.json` · sha256:12aa32b862a5 · sujo
- `edicoes/2026-10-13-mundo-7d/previa/cena.js` · sha256:a103de9e5009 · sujo
- `edicoes/2026-10-13-mundo-7d/previa/gerar_cena.py` · sha256:88d67f202d93 · sujo
- `edicoes/2026-10-13-mundo-7d/video-avatar-v2.mp4.envio-v3.json` · sha256:48dd2feba514 · sujo
- `edicoes/2026-10-13-mundo-7d/video-avatar.mp4.envio-v3.json` · sha256:2a68d6d22606 · sujo
- `edicoes/2026-10-13-mundo-7d/yt-original.txt` · sha256:eac4426d9051 · sujo
- `edicoes/2026-10-13-semana-foto/avatar/APROVADO_HEYGEN` · sha256:f5f47743b1d3 · sujo
- `edicoes/2026-10-13-semana-foto/avatar/fala.txt` · sha256:a666780ddf77 · sujo
- `edicoes/2026-10-13-semana-foto/avatar/retempo.py` · sha256:41e4acfe252f · sujo
- `edicoes/2026-10-13-semana-foto/avatar/tempos.json` · sha256:6904d4f879a1 · sujo
- `edicoes/2026-10-13-semana-foto/avatar/video_id.txt` · sha256:2ed9030782ec · sujo
- `edicoes/2026-10-13-semana-foto/falas.json` · sha256:cf0502b393d3 · sujo
- `edicoes/2026-10-13-semana-foto/gerar_cena.py` · sha256:fbf2a1f36e93 · sujo
- `edicoes/2026-10-13-semana-foto/narrar.py` · sha256:b2dc0ad38dc1 · sujo
- `edicoes/2026-10-13-semana-foto/om/prev15_capitais.json` · sha256:f355ea5f94e2 · sujo
- `edicoes/2026-10-13-semana-foto/om/prev15_grade.json` · sha256:17c90fd9fc30 · sujo
- `edicoes/2026-10-13-semana-foto/om/prev15_resumo.json` · sha256:8374f57d120d · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/bruto/cemaden_getJson2_todas_ufs.json` · sha256:62b683e1db2f · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/bruto/inmet_avisos_ativos.json` · sha256:73ddac0caa79 · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/bruto/inmet_estacoes_tentativas.json` · sha256:ed0f6b0eb2e1 · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/bruto/noaa_metar_brasil_24h.json` · sha256:03f32480e20e · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/bruto/openmeteo_capitais_3d.json` · sha256:402694e4b665 · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/bruto/previsao7d.json` · sha256:16a240552e84 · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/bruto/resumo.json` · sha256:1e1211248eaf · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/dados.md` · sha256:fadeeb411aa5 · sujo
- `edicoes/2026-10-13-semana-foto/pesquisa/noticias.md` · sha256:41b9d3ba0d16 · sujo

### Repo do trabalho: /home/nmaldaner/projetos/filme-blender-claude
- commit: 49de00337f83980abafe6a28065b81645ff570f3 · branch: main
- arquivos sujos: 1
- impressão de todos os sujos: d10e38ae411a75d3
- `exemplos/robo_prova.py` · sha256:f684d96246d8 · sujo
<!-- handoff-estado:fim -->
