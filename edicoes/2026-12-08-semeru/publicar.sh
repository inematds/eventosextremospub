#!/usr/bin/env bash
# Publica o video-avatar.mp4 JÁ RENDERIZADO E CONFERIDO (não refaz nada): x3 (lives10 + redes) -> bot v3 -> git. Não duplica.
set -uo pipefail
E="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$E/../.." && pwd)"
BOT="$HOME/projetos/refazvideo/ferramentas/enviar_bot_v3.mjs"
V="$E/video-avatar.mp4"
cd "$E"
exec 9>"$E/.terminar.lock"; flock -n 9 || { echo "terminar/publicar já rodando"; exit 1; }
grep -q 'na fila: item' publicar.log 2>/dev/null && { echo "já está na fila do x3: $(grep 'na fila: item' publicar.log | head -1)"; exit 0; }
[ -s "$V" ] && grep -q 'render pronto' terminar.log || { echo "ERRO: vídeo com avatar não está pronto"; exit 1; }
TIT="$(head -1 yt.txt | cut -c1-88) #Shorts"
timeout 900 "$HOME/projetos/yt-pub-x3/yt-pub-x3" enviar-arquivo "$V" --canal lives10 --titulo "$TIT" \
  --contexto "Short avulso 'Eventos Extremos' do INEMA com Nei Maldaner: erupção do vulcão Semeru, em Java, Indonésia, 08/12/2026. Nunca usar a palavra morte nem derivados. Dados com fonte na tela. Publicado em 09/12/2026: os fatos são de terça-feira, 08/12; nos textos escrever 'terça-feira (08/12)', nunca 'hoje', 'nesta noite' ou 'desta noite'. Curso gratuito em https://inema.club." \
  --contexto-arquivo "$E/yt.txt" --quando fila --origem "clima/2026-12-08-semeru" --esperar 600 > publicar.log 2>&1
ITEM=$(sed -nE 's/.*na fila: item ([0-9]+).*/\1/p' publicar.log | head -1)
ID=$(grep -o 'watch?v=[A-Za-z0-9_-]*' publicar.log | tail -1 | cut -d= -f2)
[ -n "$ITEM$ID" ] || { echo "ERRO: x3 não aceitou: $(tail -2 publicar.log)"; exit 2; }
if [ -n "$ID" ]; then ST="✅ JÁ PUBLICADO no lives10: https://www.youtube.com/shorts/$ID"; echo "$ID" > youtube-lives10.txt
else ST="Na fila do x3: item $ITEM (aguardando publicação)"; fi
rm -f "$V.envio-v3.json"
node "$BOT" "$V" "Vulcão Semeru · 08/12 · $ST" || echo "falhou o envio ao v3"
cd "$R"
A=(); for f in falas.json gerar_cena.py narrar.py montar_imgs.py baixar_fotos.py terminar.sh publicar.sh yt.txt CONTINUAR.md pesquisa/noticias.md imgs/creditos.json imgs/pedido-codex.txt avatar/fala.txt avatar/tempos.json avatar/video_id.txt avatar/APROVADO_HEYGEN youtube-lives10.txt; do
  p="edicoes/2026-12-08-semeru/$f"; [ -f "$p" ] && ! git check-ignore -q "$p" && A+=("$p"); done
git add -- "${A[@]}" && git -c user.name=inematds -c user.email=inematds@gmail.com commit -qm "Vulcão Semeru 08/12 (avulso): $ST" -- "${A[@]}" \
  && git pull -q --rebase --autostash && git push -q && echo "push ok" || echo "git falhou"
echo "$ST"
