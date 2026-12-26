#!/usr/bin/env bash
# Mapa (modo avatar) + avatar do HeyGen na faixa 1080x608 em y=1110 (formato 9:16 do explicavideos) + trilha.
# Voz do HeyGen chega ~-26 dB: loudnorm a -14 LUFS (padrão de short) antes de mixar (09/10/2026).
# uso: motor/compor_avatar.sh <pasta-da-edicao> [saida.mp4]   (precisa de <edicao>/avatar/avatar.mp4 e cena.js gerado com --avatar)
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
E="$(cd "$1" && pwd)"; SAIDA="${2:-$E/video-avatar.mp4}"
MUSICA="${MUSICA:-$HOME/projetos/cardshorts/musicas/tensa.mp3}"
A="$E/avatar/avatar.mp4"
LAYOUT="${LAYOUT:-faixa}"   # faixa = 1080x608 em y=1110 (explicavideos) · canto = rosto 400x453 embaixo à direita · largo = 16:9, avatar 640x1080 à direita (cena com layout "largo")
# Render na vaga render da MÁQUINA (motor/vaga.sh → ~/projetos/wifi/scripts/fila-vaga, 09/11/2026): o script inteiro (chromium + ffmpeg)
# entra na vaga; já dentro dela (RENDER_FILA_DONO, ex.: prévia) roda direto. Espera RENDER_ESPERA_MIN (45 min); estourou → sai 75 =
# máquina ocupada. Sem a fila instalada (VPS6) vale o .render.lock de antes.
VAGA="$AQUI/../motor/vaga.sh"
if [ -z "${RENDER_FILA_DONO:-}" ] && [ -x "${VAGA_CMD:-$HOME/projetos/wifi/scripts/fila-vaga}" ]; then
  RENDER_ESPERA_MIN="${RENDER_ESPERA_MIN:-45}" exec bash "$VAGA" render "eventosextremospub-$(basename "$AQUI")-avatar" bash "$0" "$@"
fi
rlock() { if [ -n "${RENDER_FILA_DONO:-}" ]; then "$@"; else flock "$AQUI/../.render.lock" "$@"; fi; }
mkdir -p "$E/build"
# PULA_RENDER=1 reaproveita build/mapa-avatar.mp4 já renderizado (retomada depois de falha na montagem, 15/10/2026)
[ "${PULA_RENDER:-}" = 1 ] && [ -s "$E/build/mapa-avatar.mp4" ] || { rlock node "$AQUI/render.mjs" "$E" "$E/build/mapa-avatar.mp4" || { echo "render falhou (rc $?); tentando de novo" >&2; rlock node "$AQUI/render.mjs" "$E" "$E/build/mapa-avatar.mp4"; }; }  # 2ª tentativa (08/11/2026)
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$A")
# fade só na música: o HeyGen termina logo após a última palavra e o fade na mistura engolia o CTA
FADE=$(python3 -c "print(max(0, $D - 1.4))")
if [ "$LAYOUT" = largo ]; then VID="[1:v]crop=640:1080:820:0,setsar=1,fps=30[av];[0:v][av]overlay=1280:0:shortest=1,drawbox=x=1276:y=0:w=4:h=1080:color=0xE2A23B@1:t=fill,drawbox=x=1304:y=1000:w=330:h=46:color=0x0b0f14@0.85:t=fill,drawbox=x=1304:y=1000:w=6:h=46:color=0xff2a1f@1:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:textfile=$AQUI/tag-nei.txt:x=1322:y=1013:fontsize=22:fontcolor=white[v];"; elif [ "$LAYOUT" = canto ]; then VID="[1:v]crop=900:1020:510:0,scale=400:453,setsar=1,fps=30[av];[0:v]drawbox=x=636:y=1286:w=408:h=461:color=0xE2A23B@1:t=fill[bg];[bg][av]overlay=640:1290:shortest=1,drawbox=x=640:y=1700:w=400:h=43:color=0x0b0f14@0.85:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:textfile=$AQUI/tag-nei.txt:x=656:y=1712:fontsize=19:fontcolor=white[v];"; else VID="[1:v]scale=1080:608,setsar=1,fps=30[av];[0:v][av]overlay=0:1110:shortest=1,drawbox=x=28:y=1652:w=390:h=44:color=0x0b0f14@0.85:t=fill,drawbox=x=28:y=1652:w=6:h=44:color=0xff2a1f@1:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:textfile=$AQUI/tag-nei.txt:x=46:y=1663:fontsize=22:fontcolor=white[v];"; fi
ffmpeg -v error -y -i "$E/build/mapa-avatar.mp4" -i "$A" -stream_loop -1 -i "$MUSICA" -filter_complex \
  "$VID
   [1:a]aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,asplit=2[voz][sc];[2:a]volume=0.2,aresample=48000[m];[m][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300,afade=t=out:st=$FADE:d=1.4[md];
   [voz][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=false:latency=true[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 23 -preset slow -maxrate 4M -bufsize 8M -c:a aac -b:a 192k -movflags +faststart -shortest "$SAIDA"
python3 "$AQUI/../motor/audio_final.py" "$SAIDA"   # volume e pico no arquivo pronto; fora do padrão = sai 3 (22/12/2026)
echo "ok $SAIDA ($(du -h "$SAIDA" | cut -f1))"
