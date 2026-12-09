#!/usr/bin/env bash
# Semeru 08/12 avulso: avatar (estúdio) -> compõe -> confere -> fila do x3 (lives10 + redes) -> bot v3. Pode rodar de novo: não duplica.
set -uo pipefail
E="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$E/../.." && pwd)"
BOT="$HOME/projetos/refazvideo/ferramentas/enviar_bot_v3.mjs"
V="$E/video-avatar.mp4"
cd "$E"
exec 9>"$E/.terminar.lock"; flock -n 9 || { echo "já rodando"; exit 0; }
falhou() {
  echo "FALHOU: $1"
  echo "Semeru 08/12 NÃO publicado: $1. Pasta: $E (rodar terminar.sh de novo retoma)." > aviso.txt
  rm -f aviso.txt.envio-v3.json; node "$BOT" "$E/aviso.txt" "🔴 Vulcão Semeru · vídeo não publicado" || true
  exit 1
}
grep -q 'na fila: item' publicar.log 2>/dev/null && { echo "já está na fila do x3"; exit 0; }
bash "$R/auto/avatar.sh" "$E" "EVX-2026-12-08-semeru" > avatar.log 2>&1 || falhou "avatar: $(grep -h ERRO avatar.log | tail -1)"
python3 "$R/motor/pausa_pergunta.py" "$E" --avatar >> avatar.log 2>&1 || falhou "pausa antes da pergunta"
python3 gerar_cena.py --canto >> avatar.log 2>&1 || falhou "cena com os tempos do avatar"
( cd "$R" && GEO=geo-br.js LAYOUT=canto motor/compor_avatar.sh "$E" "$V" ) > build-avatar.log 2>&1 || falhou "render com avatar (rc=$?)"
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" | cut -d. -f1)
[ "${DUR:-0}" -gt 60 ] && [ "$DUR" -lt 180 ] || falhou "duração fora do esperado (${DUR}s)"
ffmpeg -nostats -i "$V" -af ebur128 -f null - 2>&1 | grep -A1 Integrated | tail -1 > lufs.txt
mkdir -p quadros; rm -f quadros/av_*.jpg
ffmpeg -v error -i "$V" -vf "fps=1/9,scale=270:-1,tile=7x2" -frames:v 1 -y quadros/av_folha.jpg
[ "${SO_RENDER:-}" = 1 ] && { echo "render pronto"; exit 0; }
TIT="$(head -1 yt.txt | cut -c1-88) #Shorts"
timeout 900 "$HOME/projetos/yt-pub-x3/yt-pub-x3" enviar-arquivo "$V" --canal lives10 --titulo "$TIT" \
  --contexto "Short avulso 'Eventos Extremos' do INEMA com Nei Maldaner: erupção do vulcão Semeru, em Java, Indonésia, 08/12/2026. Nunca usar a palavra morte nem derivados. Dados com fonte na tela. Curso gratuito em https://inema.club." \
  --contexto-arquivo "$E/yt.txt" --quando fila --origem "clima/2026-12-08-semeru" --esperar 600 > publicar.log 2>&1
ITEM=$(sed -nE 's/.*na fila: item ([0-9]+).*/\1/p' publicar.log | head -1)
ID=$(grep -o 'watch?v=[A-Za-z0-9_-]*' publicar.log | tail -1 | cut -d= -f2)
[ -n "$ITEM$ID" ] || falhou "x3 não aceitou: $(tail -1 publicar.log | cut -c1-200)"
if [ -n "$ID" ]; then ST="✅ JÁ PUBLICADO no lives10: https://www.youtube.com/shorts/$ID"; echo "$ID" > youtube-lives10.txt
else ST="Na fila do x3: item $ITEM (aguardando publicação)"; fi
rm -f "$V.envio-v3.json"
node "$BOT" "$V" "Vulcão Semeru · 08/12 · $ST" || echo "falhou o envio ao v3"
cd "$R"
A=(); for f in falas.json gerar_cena.py narrar.py montar_imgs.py baixar_fotos.py terminar.sh yt.txt CONTINUAR.md pesquisa/noticias.md imgs/creditos.json imgs/pedido-codex.txt avatar/fala.txt avatar/tempos.json avatar/video_id.txt avatar/APROVADO_HEYGEN youtube-lives10.txt; do
  p="edicoes/2026-12-08-semeru/$f"; [ -f "$p" ] && ! git check-ignore -q "$p" && A+=("$p"); done
git add -- "${A[@]}" && git -c user.name=inematds -c user.email=inematds@gmail.com commit -qm "Vulcão Semeru 08/12 (avulso): $ST" -- "${A[@]}" \
  && git pull -q --rebase --autostash && git push -q && echo "push ok" || echo "git falhou"
echo "$ST"
