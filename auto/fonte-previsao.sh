#!/usr/bin/env bash
# Previsão do Dia (Nei, 15/10/2026): pega o último vídeo do canal de previsão (YouTube UCGEnQh_FXX9Qny0BqmUbZ2g), baixa e transcreve (inemavox) em <ED>/fonte/.
# O canal é só a fonte da verdade: nunca é citado no vídeo (mesma regra do Clima do DIA).
# Prefere o vídeo de HOJE (o canal posta entre 08:30 e 09:45, às vezes ao meio-dia): procura de 10 em 10 min até ESPERA (padrão 12:00);
# sem vídeo de hoje, usa o último ainda não usado de ONTEM; nada disso → sai 3. Vídeo já usado fica em auto/previsao-usados.txt.
# uso: auto/fonte-previsao.sh <pasta da edição> <AAAA-MM-DD>   → 0 = fonte/transcript.txt pronto; 3 = sem vídeo novo
# Sem vídeo de hoje no YouTube, vale o reel de HOJE da página do Facebook do mesmo meteorologista (auto/fb_reels.py; Nei, 16/10/2026).
# FONTE_ID=<id> (ou fb:<id> para reel do Facebook) força um vídeo; SO_ESCOLHER=1 só mostra o escolhido (teste, não baixa nem marca).
set -uo pipefail
# Download pelo Python do inemavox: o do sistema tem yt-dlp antigo e o YouTube recusa ("Requested format is not available", 29/12/2026).
PYVOX="$HOME/projetos/inemavox/venv/bin/python"; [ -x "$PYVOX" ] || { echo "AVISO: sem o Python do inemavox; usando o do sistema (yt-dlp pode ser antigo)" >&2; PYVOX=python3; }
AUTO="$(cd "$(dirname "$0")" && pwd)"
ED="$1"; DIA="$2"; F="$ED/fonte"; mkdir -p "$F"
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"; USADOS="$RAIZ/auto/previsao-usados.txt"; touch "$USADOS"
CANAL="https://www.youtube.com/channel/UCGEnQh_FXX9Qny0BqmUbZ2g/videos"
FIM=$(date -d "$DIA ${ESPERA:-12:00}" +%s)
HOJE=$(date -d "$DIA" +%Y%m%d); ONTEM=$(date -d "$DIA -1 day" +%Y%m%d)
[ -s "$F/transcript.txt" ] && { echo "fonte já transcrita"; exit 0; }

# últimos vídeos abertos (sem membros), com a data de envio: "id|aaaammdd|título"
lista(){ python3 "$AUTO/fontes_youtube.py" previsao "$F/diagnostico"; }
novo(){ grep -vxFf <(cut -d' ' -f1 "$USADOS") <(cut -d'|' -f1); }   # ids que ainda não foram usados

ID="${FONTE_ID:-}"
while [ -z "$ID" ]; do
  L=$(lista); RC_YT=$?
  printf "%s\n%s\n" "$(date -Is) YouTube rc=$RC_YT" "$L" >> "$F/consultas.log"
  ID=$(echo "$L" | grep -F "|$HOJE|" | novo | head -1)
  [ -n "$ID" ] && break
  LF=$(timeout 600 python3 "$AUTO/fb_reels.py" 8 2>> "$F/facebook-erros.log"); RC_FB=$?
  printf "%s\n%s\n" "$(date -Is) Facebook rc=$RC_FB" "$LF" >> "$F/consultas.log"
  L="$L
$LF"
  ID=$(echo "$LF" | grep -F "|$HOJE|" | novo | head -1)
  [ -n "$ID" ] && { echo "sem vídeo de hoje no YouTube: uso o reel de hoje do Facebook"; break; }
  if [ "$(date +%s)" -ge "$FIM" ]; then
    ID=$(echo "$L" | grep -F "|$ONTEM|" | novo | head -1)
    [ -n "$ID" ] && { echo "sem vídeo de hoje até ${ESPERA:-12:00}: uso o de ontem"; break; }
    if [ "$RC_YT" != 0 ] || [ "$RC_FB" != 0 ]; then echo "consulta inconclusiva (YouTube rc=$RC_YT, Facebook rc=$RC_FB); ver fonte/diagnostico e facebook-erros.log"; exit 4; fi
    echo "nenhum vídeo novo de hoje nem de ontem (fontes consultadas com sucesso)"; exit 3
  fi
  echo "$(date +%T) vídeo de hoje ainda não saiu"; sleep 600
done
echo "fonte: $ID · $(echo "${L:-}" | grep -F -- "$ID|" | cut -d'|' -f2-)"
[ "${SO_ESCOLHER:-}" = 1 ] && exit 0
echo "$ID" > "$F/video_id.txt"
trap '[ -s "$F/transcript.txt" ] && bash "$AUTO/telas_fonte.sh" "$F" > "$F/telas.log" 2>&1' EXIT  # telas da fonte para o roteirista (Nei, 16/10/2026)
case "$ID" in fb:*) URL="https://www.facebook.com/reel/${ID#fb:}";; *) URL="https://www.youtube.com/watch?v=$ID";; esac
timeout 90 yt-dlp --skip-download --print "%(upload_date)s|%(title)s" -- "$URL" > "$F/video_info.txt" 2>/dev/null
# 1º a legenda automática do YouTube (segundos, 15/10/2026); sem ela, baixa e transcreve com o Whisper (≈45 min com a máquina cheia)
if [ "${ID#fb:}" = "$ID" ] && python3 "$AUTO/legenda_yt.py" "$ID" "$F"; then echo "$ID $DIA" >> "$USADOS"; echo "transcrito: $(wc -w < "$F/transcript.txt") palavras (legenda do YouTube)"; exit 0; fi
echo "sem legenda do YouTube: Whisper"
cd "$HOME/projetos/inemavox" || exit 1
# Bloqueio de robô do YouTube ("Sign in to confirm you're not a bot") é passageiro: os mesmos cookies baixaram 2 h depois (27/11/2026).
# Com bloqueio, tenta de 10 em 10 min até ESPERA; depois cai no reel de HOJE do Facebook (plano B que já existe).
robo(){ grep -q "not a bot" "$F/baixar.log" 2>/dev/null; }
baixa(){  # $1 = URL → M = mp4 baixado (vazio se falhou); outras falhas: 3 tentativas de 2 em 2 min
  local k=0; M=""
  while :; do
    k=$((k+1)); rm -rf "$F/dl"; timeout 1800 "$PYVOX" baixar_v1.py --url "$1" --outdir "$F/dl" --quality 720p > "$F/baixar.log" 2>&1
    cp "$F/baixar.log" "$F/baixar-$k.log"
    M=$(ls -S "$F"/dl/*.mp4 2>/dev/null | head -1); [ -n "$M" ] && return 0
    if robo; then
      [ "$(date +%s)" -ge "$FIM" ] && return 1
      echo "$(date +%T) YouTube bloqueou como robô (tentativa $k): nova tentativa em 10 min"; sleep 600
    else
      [ "$k" -ge 3 ] && return 1; sleep 120
    fi
  done
}
baixa "$URL"
if [ -z "${M:-}" ] && [ "${ID#fb:}" = "$ID" ] && robo; then
  echo "YouTube seguiu bloqueando como robô até ${ESPERA:-12:00}: procuro o reel de hoje do Facebook"
  LF=$(timeout 600 python3 "$AUTO/fb_reels.py" 8 2>> "$F/facebook-erros.log"); RC_FB=$?
  printf "%s\n%s\n" "$(date -Is) Facebook (plano B do bloqueio) rc=$RC_FB" "$LF" >> "$F/consultas.log"
  FB=$(echo "$LF" | grep -F "|$HOJE|" | novo | head -1)
  if [ -n "$FB" ]; then
    echo "fonte: $FB · $(echo "$LF" | grep -F -- "$FB|" | cut -d'|' -f2-)"
    ID="$FB"; echo "$ID" > "$F/video_id.txt"; URL="https://www.facebook.com/reel/${ID#fb:}"
    timeout 90 yt-dlp --skip-download --print "%(upload_date)s|%(title)s" -- "$URL" > "$F/video_info.txt" 2>/dev/null
    baixa "$URL"
  else
    echo "download falhou: YouTube bloqueou como robô até ${ESPERA:-12:00} e não há reel de hoje no Facebook (os cookies estão bons; é bloqueio passageiro do YouTube)"; exit 1
  fi
fi
[ -n "${M:-}" ] || { if robo; then echo "download falhou: YouTube bloqueou como robô até ${ESPERA:-12:00} (os cookies estão bons; é bloqueio passageiro do YouTube)"; else echo "download falhou: $(tail -1 "$F/baixar.log")"; fi; exit 1; }
mv "$M" "$F/video.mp4"; rm -rf "$F/dl"
# máquina cheia → Groq (Nei, 15/10/2026: "o groq entra se temos muita coisa ao mesmo tempo"); livre ou falha → Whisper local
python3 "$AUTO/groq_transcrever.py" "$F/video.mp4" "$F" > "$F/groq.log" 2>&1 && { echo "$ID $DIA" >> "$USADOS"; echo "transcrito: $(wc -w < "$F/transcript.txt") palavras (Groq)"; exit 0; }
echo "Groq: $(tail -1 "$F/groq.log")"
for k in 1 2 3; do  # GPU disputada por outras narrações: tenta de novo
  # Whisper local na vaga gpu da máquina (motor/vaga.sh → wifi/scripts/fila-vaga, 09/11/2026); 75 = máquina ocupada → sai 75 (sem marcar o vídeo como usado)
  GPU_ESPERA_MIN="${GPU_ESPERA_MIN:-60}" bash "$AUTO/../motor/vaga.sh" gpu eventosextremospub-whisper timeout 5400 python3 transcrever_v1.py --in "$F/video.mp4" --outdir "$F" --whisper-model large-v3 --src pt > "$F/transcrever.log" 2>&1; rc=$?
  [ "$rc" = 75 ] && { echo "máquina ocupada: a vaga gpu não abriu a tempo para o Whisper"; exit 75; }
  [ "$rc" = 0 ] && [ -s "$F/transcript.txt" ] && break; sleep 120
done
[ -s "$F/transcript.txt" ] || { echo "transcrição falhou: $(tail -1 "$F/transcrever.log")"; exit 1; }
echo "$ID $DIA" >> "$USADOS"
echo "transcrito: $(wc -w < "$F/transcript.txt") palavras"
