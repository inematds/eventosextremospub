#!/usr/bin/env bash
# Agenda o Short do clima no Instagram eventos.extremos (Reel, até 180 s) e no TikTok eventos.extremos, marca "eventosextremos" (blogId 7800440) no Metricool da conta inematds
# (conector MCP "metricool-inematds", apelido "metritds"). Ligado em 04/11/2026 no inema.tds; no mesmo dia o Nei
# mandou trocar: "o conteúdo do eventosextremos não deve ser no inematds e sim em outro canal chamado eventosextremos".
# Nunca publica na marca inema.tds: se nenhuma conta do eventos.extremos estiver conectada na marca, não agenda e avisa.
# Instagram só se a conta ligada for eventos.extremos (Nei, 04/11/2026: "este é o canal do evento extremo no instagram"). Chamado pelo auto/rodar.sh depois do YouTube.
# uso: auto/metritds.sh <pasta-da-edição> [video.mp4]
#   publica em agora + 10 min. RASCUNHO=1 agenda como rascunho · SEM_BOT=1 não avisa no v3 · FORCAR=1 refaz.
# Vídeo público para o Metricool: anexo da release "social" do repo público inematds/eventosextremospub.
set -uo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$PATH"
ED="$(cd "$1" && pwd)"; V="${2:-}"
[ -z "$V" ] && for c in video-avatar.mp4 video-14.mp4 video.mp4; do [ -s "$ED/$c" ] && { V="$ED/$c"; break; }; done
LOG="$ED/metritds.log"; exec > >(tee -a "$LOG") 2>&1
echo "== $(date '+%F %T') metritds $ED ($V)"
[ -s "$V" ] || { echo "sem vídeo"; exit 1; }
# Só com avatar (Nei, 05/11/2026: "metritds ativo para a marca eventosextremos, sempre com avatar e pronto pode publicar
# nos canais disponíveis", Instagram + TikTok eventos.extremos). Versão só com mapa (video.mp4) nunca vai.
{ [ -s "$ED/avatar/avatar.mp4" ] && [ "$(basename "$V")" != video.mp4 ]; } || { echo "sem avatar: não agenda ($V)"; exit 6; }
[ -s "$ED/yt.txt" ] || { echo "sem yt.txt"; exit 1; }
[ -s "$ED/metritds.txt" ] && [ -z "${RASCUNHO:-}${FORCAR:-}" ] && { echo "já agendado ($(head -1 "$ED/metritds.txt")): nada a fazer"; exit 0; }
# Trava engloba leitura da agenda, criação e recibo; mesma chave da família Metricool.
mkdir -p "$HOME/.local/share/metricool-intervalo"
exec 9>"$HOME/.local/share/metricool-intervalo/inematds_eventosextremos.publicacao.lock"
flock -w 3600 9 || { echo "outra publicação segurou a trava"; exit 1; }
[ -s "$ED/metritds.txt" ] && [ -z "${RASCUNHO:-}${FORCAR:-}" ] && exit 0
BOT="$HOME/projetos/refazvideo/ferramentas/enviar_bot_v3.mjs"

ALVO=$(( $(date +%s) + 600 ))
# trava de 1 h entre posts da mesma marca (Nei, 12/11/2026); INTERVALO_LIVRE=1 = o Nei autorizou juntar
INT_ERRO=""
if [ -z "${RASCUNHO:-}" ]; then
  NOVO=$(python3 "$RAIZ/auto/intervalo.py" --conector metricool-inematds --marca "eventosextremos" --alvo "$ALVO") && ALVO="$NOVO" || INT_ERRO=1
fi
QUANDO_UTC=$(date -u -d "@$ALVO" +%Y-%m-%dT%H:%M:00)   # UTC: o Metricool deslocou 1 h o horário local perto da meia-noite
QUANDO_BR=$(TZ=America/Sao_Paulo date -d "@$ALVO" '+%d/%m %H:%M')

# 1. link público do vídeo
NOME="clima-$(basename "$ED")-social.mp4"
gh release view social -R inematds/eventosextremospub >/dev/null 2>&1 || \
  gh release create social -R inematds/eventosextremospub --title "Vídeos para redes sociais" \
     --notes "Cópias dos Shorts do clima usadas pelo Metricool (TikTok eventosextremos)." >/dev/null
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
# Preservar o master; cópia leve para a ingestão do Metricool.
"$HOME/projetos/wifi/scripts/fila-vaga" render clima-social -- ffmpeg -v error -y -i "$V" \
  -vf "scale='min(720,iw)':-2" -c:v libx264 -preset veryfast -crf 26 -maxrate 1200k -bufsize 2400k \
  -pix_fmt yuv420p -c:a copy -movflags +faststart "$TMP/$NOME" || exit 1
python3 "$(dirname "$0")/../motor/audio_final.py" "$TMP/$NOME" --so-medir || { echo "a cópia para as redes saiu com defeito: não subo"; exit 1; }   # 22/12/2026
gh release upload social "$TMP/$NOME" -R inematds/eventosextremospub --clobber || { echo "Falhou: upload na release"; rm -rf "$TMP"; exit 1; }
rm -rf "$TMP"
MEDIA=$(python3 "$RAIZ/auto/resolver_midia.py" "https://github.com/inematds/eventosextremospub/releases/download/social/$NOME") || exit 1

# 2. legenda: yt.txt (título + pontos) + YouTube + hashtags
TIT=$(head -1 "$ED/yt.txt")
YTID=$(head -1 "$ED/youtube-lives10.txt" 2>/dev/null)
{
  head -c 1500 "$ED/yt.txt"; echo
  [ -n "$YTID" ] && echo "No YouTube: https://www.youtube.com/shorts/$YTID"
  echo "Aprenda inteligência artificial em inema.club"
  echo "#clima #previsaodotempo #tempo #chuva #alerta #inemaclub"
} > "$ED/metritds-texto.txt"

# 3. agenda pelo conector metricool-inematds (claude -p, assinatura)
DURV=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" 2>/dev/null | cut -d. -f1)
IGOK=$([ "${DURV:-999}" -le 180 ] && echo sim || echo "não (vídeo de ${DURV}s; Reel aceita até 180 s)")
PEDIDO="Use só as ferramentas do servidor MCP metricool-inematds.
1) getBrandSettings: pegue o blogId da marca de label exatamente \"eventosextremos\" (NUNCA use a marca inema.tds nem outra).
   Redes válidas nessa marca (confira em networksData):
   - instagram: só se instagramData for exatamente \"eventos.extremos\" e o Instagram estiver liberado ($IGOK).
   - tiktok: só se tiktokData for exatamente \"eventos.extremos\".
   Se nenhuma rede for válida, NÃO agende nada e responda ok=false com erro \"nenhuma rede do eventos.extremos conectada na marca eventosextremos\".
2) Antes de criar, consulte getScheduledPosts desta marca no dia da publicação. Se já existir um post com o mesmo link de mídia e texto, devolva o recibo dele, sem criar outro.
   Se não existir, createScheduledPost UMA vez, só com as redes válidas em providers (nenhuma outra):
   date = ${QUANDO_UTC}Z ; publicationDate = {dateTime: \"${QUANDO_UTC}\", timezone: \"UTC\"}
   media = [\"$MEDIA\"] ; text = conteúdo exato do arquivo $ED/metritds-texto.txt (leia com a ferramenta Read)
   draft = $([ -n "${RASCUNHO:-}" ] && echo true || echo false) ; autoPublish = true
   tiktokData (só se tiktok for válido) = {privacyOption: \"PUBLIC_TO_EVERYONE\", title: primeira linha do texto (até 90 caracteres), isAigc: true}
   instagramData (só se instagram for válido) = {type: \"REEL\", showReelOnFeed: true, isAiGenerated: true}
3) Responda APENAS uma linha JSON, sem crase: {\"ok\":true|false,\"redes\":[...],\"planner\":[plannerUrl...],\"erro\":\"texto do erro ou vazio\"}"
cd "$ED"
if [ -n "$INT_ERRO" ]; then OUT='{"ok":false,"erro":"trava de 1 h: não consegui ler a agenda da marca, não agendei"}'; else
OUT=$(printf '%s' "$PEDIDO" | timeout 900 python3 "$RAIZ/auto/ia_motor.py" executar metricool_publicacao --pasta "$ED" --agente \
      --arquivo "$ED/metritds-texto.txt" \
      --ferramentas "mcp__metricool-inematds__getBrandSettings mcp__metricool-inematds__getScheduledPosts mcp__metricool-inematds__createScheduledPost Read" 2>&1)
fi
echo "claude: $OUT"
J=$(printf '%s' "$OUT" | grep -o '{.*"ok".*}' | tail -1)
campo() { printf '%s' "$J" | python3 -c "import sys,json
try: d=json.loads(sys.stdin.read())
except Exception: d={}
v=d.get('$1','');print(', '.join(v) if isinstance(v,list) else v)" 2>/dev/null; }
OK=$(printf '%s' "$J" | python3 -c 'import sys,json;print("1" if json.loads(sys.stdin.read() or "{}").get("ok") else "")' 2>/dev/null)
REDES=$(campo redes); PLAN=$(campo planner); ERRO=$(campo erro)

FAIXA="🟦🟦🟦🟦🟦🟦🟦🟦🟦🟦🟦🟦"
if [ -n "$OK" ]; then
  [ -z "${RASCUNHO:-}" ] && printf '%s\n%s\n' "$QUANDO_BR" "$REDES" > "$ED/metritds.txt"
  [ -z "${RASCUNHO:-}" ] && python3 "$RAIZ/auto/intervalo.py" --registrar --marca "eventosextremos" --alvo "$ALVO"
  MSG="$FAIXA
🔵 PUBLICADO DIRETO · eventos.extremos (metritds) $([ -n "${RASCUNHO:-}" ] && echo '(RASCUNHO DE TESTE)')
$FAIXA
$TIT
Quando: $QUANDO_BR · Redes: ${REDES:-?}
Instagram: https://www.instagram.com/eventos.extremos/
TikTok: https://www.tiktok.com/@eventos.extremos
Metricool: ${PLAN:-https://app.metricool.com/planner}"
else
  MSG="$FAIXA
⚠ METRITDS: NÃO AGENDOU (eventos.extremos)
$FAIXA
$TIT
Erro: ${ERRO:-$(printf '%s' "$OUT" | tail -c 300)}
Log: $LOG"
fi
echo "$MSG"
if [ -z "${SEM_BOT:-}" ] && [ -z "$OK" ]; then   # v3 só se der erro (Nei, 06/11/2026: não mandar os links do Metricool quando dá certo)
  CAPA="$ED/metritds-capa.jpg"
  ffmpeg -v error -y -ss 3 -i "$V" -frames:v 1 -vf scale=540:-2 "$CAPA"
  rm -f "$CAPA.envio-v3.json"
  node "$BOT" "$CAPA" "$MSG" || echo "falhou o envio ao bot"
fi
[ -n "$OK" ]
