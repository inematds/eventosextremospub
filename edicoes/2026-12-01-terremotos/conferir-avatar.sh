#!/usr/bin/env bash
# confere do vigia continua: "pronto" só quando o HeyGen terminou E nenhum avatar.sh/terminar.sh desta edição está rodando
E=/home/nmaldaner/projetos/eventosextremospub/edicoes/2026-12-01-terremotos
if pgrep -f "auto/avatar.sh edicoes/2026-12-01-terremotos|2026-12-01-terremotos/terminar.sh" >/dev/null; then echo "sessão original trabalhando"; echo esperando; exit 0; fi
[ -s "$E/video-avatar.mp4.envio-v3.json" ] && { echo pronto; exit 0; }
[ -s "$E/avatar/avatar.mp4" ] && { echo pronto; exit 0; }
cd ~/projetos/explicavideos/engine && python3 -c "import heygen_read as h,sys; s=(h.get('/v3/videos/'+sys.argv[1]).get('data') or {}).get('status','?'); print(s); print('pronto' if s=='completed' else 'esperando')" "$(cat $E/avatar/video_id.txt)"
