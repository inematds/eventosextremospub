#!/usr/bin/env bash
# Fecha o piloto "Terremoto grande" 01/12/2026 depois que o avatar do HeyGen (estúdio) chegou:
# pausa da pergunta → cena canto → render com avatar (motor-sismo) → loudness → bot v3. Sem YouTube (piloto aguarda aprovação do Nei).
set -euo pipefail
ED="$(cd "$(dirname "$0")" && pwd)"; RAIZ="$(cd "$ED/../.." && pwd)"
V="$ED/video-avatar.mp4"
[ -s "$ED/avatar/avatar.mp4" ] && [ -s "$ED/avatar/tempos.json" ] || { echo "ERRO: avatar/avatar.mp4 ou avatar/tempos.json ausente (rode antes: bash $RAIZ/auto/avatar.sh $ED 'Terremoto grande 01-12-2026')"; exit 2; }
python3 "$RAIZ/motor/pausa_pergunta.py" "$ED" --avatar
( cd "$ED" && python3 gerar_cena.py --canto )
( cd "$RAIZ" && GEO=geo-mundo.js LAYOUT=canto motor-sismo/compor_avatar.sh "$ED" "$V" > "$ED/build-avatar.log" 2>&1 )
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" | cut -d. -f1)
LUFS=$(ffmpeg -nostats -i "$V" -filter_complex ebur128 -f null - 2>&1 | grep -A1 "Integrated loudness" | grep -o -- "-\?[0-9.]* LUFS" | tail -1)
echo "vídeo com avatar: ${DUR}s, $LUFS"
[ "$DUR" -lt 180 ] || { echo "ERRO: ${DUR}s (Short nunca chega a 3 min)"; exit 3; }
if [ "${SEM_BOT:-}" != 1 ]; then
  rm -f "$V.envio-v3.json"
  node "$HOME/projetos/refazvideo/ferramentas/enviar_bot_v3.mjs" "$V" "🌋 PILOTO · Terremoto grande · 01/12/2026 · ${DUR}s · $LUFS
Novo modelo de terremotos (motor-sismo, dados USGS). Não publicado: aguardando sua aprovação.
$(head -c 700 "$ED/yt.txt")"
fi
echo "Terminei: piloto Terremoto grande enviado ao v3"
