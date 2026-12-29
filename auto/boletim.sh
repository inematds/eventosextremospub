#!/usr/bin/env bash
# Clima do DIA: espera o boletim de meteorologia do dia sair no canal-fonte, baixa e transcreve (inemavox) em <ED>/fonte/.
# O canal é só a fonte da verdade: nunca é citado no vídeo (Nei, 13/10/2026).
# uso: auto/boletim.sh <pasta da edição> <AAAA-MM-DD>   → 0 = fonte/transcript.txt pronto; 3 = não saiu boletim até o limite
# LIMITE=HH:MM (padrão 17:00) = até quando procurar, de 10 em 10 min.
set -uo pipefail
# Download pelo Python do inemavox: o do sistema tem yt-dlp antigo e o YouTube recusa ("Requested format is not available", 29/12/2026).
PYVOX="$HOME/projetos/inemavox/venv/bin/python"; [ -x "$PYVOX" ] || { echo "AVISO: sem o Python do inemavox; usando o do sistema (yt-dlp pode ser antigo)" >&2; PYVOX=python3; }
AUTO="$(cd "$(dirname "$0")" && pwd)"
ED="$1"; DIA="$2"; F="$ED/fonte"; mkdir -p "$F"
CANAL="https://www.youtube.com/channel/UCGXu6BQZDlJhj99-wFroUEA/videos"
FIM=$(date -d "$DIA ${LIMITE:-17:00}" +%s)
[ -s "$F/transcript.txt" ] && { echo "boletim já transcrito"; exit 0; }
D1=$(date -d "$DIA" +%d/%m/%Y); D2=$(date -d "$DIA" +%m/%d/%Y)   # o yt-dlp às vezes traz o título traduzido (data em mm/dd)
ID=""
while :; do
  # boletim aberto do dia: título "Brasil | ... (dd/mm/aaaa)"; vídeo de membros fica de fora
  L=$(python3 "$AUTO/fontes_youtube.py" dia "$F/diagnostico"); RC_YT=$?
  printf "%s\n%s\n" "$(date -Is) YouTube rc=$RC_YT" "$L" >> "$F/consultas.log"
  ID=$(echo "$L" | grep -F -e "|$D1|" -e "|$D2|" | head -1 | cut -d'|' -f1)
  [ -n "$ID" ] && break
  [ "$(date +%s)" -ge "$FIM" ] && {
    [ "$RC_YT" = 0 ] || { echo "consulta do boletim inconclusiva; ver fonte/diagnostico/youtube-erros.log"; exit 4; }
    echo "nenhum boletim de $D1 até ${LIMITE:-17:00} (canal consultado com sucesso)"; exit 3;
  }
  echo "$(date +%T) boletim de $D1 ainda não saiu"; sleep 600
done
echo "boletim: $ID"; echo "$ID" > "$F/video_id.txt"
trap '[ -s "$F/transcript.txt" ] && bash "$AUTO/telas_fonte.sh" "$F" > "$F/telas.log" 2>&1' EXIT  # telas da fonte para o roteirista (Nei, 16/10/2026)
# 1º a legenda automática do YouTube (segundos, 15/10/2026); sem ela, baixa e transcreve com o Whisper (≈45 min com a máquina cheia)
if python3 "$AUTO/legenda_yt.py" "$ID" "$F"; then echo "transcrito: $(wc -w < "$F/transcript.txt") palavras (legenda do YouTube)"; exit 0; fi
echo "sem legenda do YouTube: Whisper"
cd "$HOME/projetos/inemavox" || exit 1
for k in 1 2 3; do
  rm -rf "$F/dl"; timeout 1800 "$PYVOX" baixar_v1.py --url "https://www.youtube.com/watch?v=$ID" --outdir "$F/dl" --quality 720p > "$F/baixar.log" 2>&1
  M=$(ls -S "$F"/dl/*.mp4 2>/dev/null | head -1); [ -n "$M" ] && break; sleep 120
done
[ -n "${M:-}" ] || { echo "download falhou: $(tail -1 "$F/baixar.log")"; exit 1; }
mv "$M" "$F/video.mp4"; rm -rf "$F/dl"
# máquina cheia → Groq (Nei, 15/10/2026: "o groq entra se temos muita coisa ao mesmo tempo"); livre ou falha → Whisper local
python3 "$AUTO/groq_transcrever.py" "$F/video.mp4" "$F" > "$F/groq.log" 2>&1 && { echo "transcrito: $(wc -w < "$F/transcript.txt") palavras (Groq)"; exit 0; }
echo "Groq: $(tail -1 "$F/groq.log")"
for k in 1 2 3; do  # GPU disputada por outras narrações: tenta de novo
  # Whisper local na vaga gpu da máquina (motor/vaga.sh → wifi/scripts/fila-vaga, 09/11/2026); 75 = máquina ocupada → sai 75
  GPU_ESPERA_MIN="${GPU_ESPERA_MIN:-60}" bash "$AUTO/../motor/vaga.sh" gpu eventosextremospub-whisper timeout 5400 python3 transcrever_v1.py --in "$F/video.mp4" --outdir "$F" --whisper-model large-v3 --src pt > "$F/transcrever.log" 2>&1; rc=$?
  [ "$rc" = 75 ] && { echo "máquina ocupada: a vaga gpu não abriu a tempo para o Whisper"; exit 75; }
  [ "$rc" = 0 ] && [ -s "$F/transcript.txt" ] && break; sleep 120
done
[ -s "$F/transcript.txt" ] || { echo "transcrição falhou: $(tail -1 "$F/transcrever.log")"; exit 1; }
echo "transcrito: $(wc -w < "$F/transcript.txt") palavras"
