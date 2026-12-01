# CONTINUAR — piloto "Terremoto grande" 01/12/2026 (eventosextremospub)

Pedido do Nei (01/12/2026): "quero criar mais um modelo sobre eventos de terremotos abalos sísmicos, mas a chamada será
terremoto grande … faça uma proposta e monte o vídeo e me manda no v3, tem de ser impactante com animações claras e
realistas; podemos ter o que está acontecendo em 24 horas mas também as impactantes nos últimos dias".

Já feito: dados USGS (pesquisa/), roteiro (falas.json), imagens Codex (imgs/), motor `motor-sismo/`, cena (gerar_cena.py),
versão mapa conferida (video.mp4, só conferência), fala enviada ao ESTÚDIO HeyGen (avatar/video_id.txt).

Falta (nesta ordem, na raiz /home/nmaldaner/projetos/eventosextremospub):
1. Se `edicoes/2026-12-01-terremotos/video-avatar.mp4.envio-v3.json` já existe: a sessão original terminou. Só grave
   CONTINUAR.resultado com "FEITO: já enviado ao v3 pela sessão original" e pare.
2. Se falta `avatar/tempos.json`: `bash auto/avatar.sh edicoes/2026-12-01-terremotos "Terremoto grande 01-12-2026"`
   (o id já está em avatar/video_id.txt: NÃO reenvia; só baixa e retemporiza).
3. `bash edicoes/2026-12-01-terremotos/terminar.sh` (cena canto → render com avatar → loudness → bot v3).
   Se o `gerar_cena.py --canto` reprovar por intervalo curto (o avatar fala mais rápido), ajuste SÓ tempos no gerar_cena.py.
4. Extraia 6 quadros do video-avatar.mp4 e olhe (abertura com data, corte subterrâneo, Chiapas, CTA, avatar no canto).

Travas: NÃO publicar no YouTube/Instagram/TikTok (piloto aguarda aprovação do Nei). Avatar só pelo estúdio, nunca pela
API de criação. Nunca a palavra "morte" (usar "vítimas"). Não mexer em `motor/` (motor dos vídeos diários).
git: só os arquivos desta edição + motor-sismo/ + geo/mundo, autor inematds; nunca `git add pesquisa/` inteiro.
