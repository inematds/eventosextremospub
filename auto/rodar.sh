#!/usr/bin/env bash
# Rodada automática do "Clima 24 h" (Short 9:16 diário, publicado no lives10 e mandado ao bot v3).
# Autorizado pelo Nei em 10/10/2026: "pode fazer pronto... não precisa minha aprovação, mas sim mandar para o bot v3" (avatar incluso).
# coleta (APIs de clima gratuitas liberadas) → pesquisa + roteiro + cena + versão mapa (claude -p, assinatura)
#   → avatar do Nei (estúdio HeyGen, assinatura) → vídeo com avatar → lives10 + bot v3 → git push.
# uso: auto/rodar.sh [AAAA-MM-DD, padrão hoje] [24h|semana|ventos|mundo|dia|previsao|alerta|sul|terremotos|sismo-alerta]   (PREVIA=1 manda antes a versão com foto do avatar)
#   alerta = segunda a sábado às 14:00: alerta dos próximos 7 dias a partir de amanhã (Nei, 05/11/2026), roteiro em auto/roteiro-alerta.md
#   semana = domingo à tarde: previsão da semana (dias 1–7) + tendência de 15 dias (Nei, 11/10/2026), roteiro em auto/roteiro-semana.md
# Teste: SEM_AVATAR=1 pula o HeyGen (ensaio; não publica sem avatar); SEM_YT=1 não publica; SEM_BOT=1 simula o bot; SEM_GIT=1 não commita.
# AV_SUF=-v2 muda o título do avatar no HeyGen (refazer quando já existe um vídeo com o título EVX-<dia>-<modo>).
# SEM_TRAVA=1 não espera a trava de outra rodada (piloto a pedido).
# Teste isolado: ED=<pasta> (não mexe na edição do dia).
# Pular um dia: linha "AAAA-MM-DD" em auto/pular.txt.
set -uo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
DIA="${1:-$(date +%F)}"; MODO="${2:-24h}"
case "$MODO" in
  24h)    SUF=ultimas-24h; ROT="clima 24h"; PROMPT_MD=roteiro.md ;;
  semana) SUF=semana; ROT="clima da semana"; PROMPT_MD=roteiro-semana.md ;;
  ventos) SUF=ventos-24h; ROT="ventos extremos 24h"; PROMPT_MD=roteiro-ventos.md ;;  # especial a pedido (13/10/2026)
  mundo)  SUF=mundo-7d; ROT="clima no mundo"; PROMPT_MD=roteiro-mundo.md ;;  # diário 18:00, aprovado pelo Nei em 13/10/2026
  dia)    SUF=clima-do-dia; ROT="clima do dia"; PROMPT_MD=roteiro-dia.md ;;  # diário após o boletim do meio-dia, aprovado pelo Nei em 13/10/2026
  alerta) SUF=alerta-7d; ROT="alerta da semana"; PROMPT_MD=roteiro-alerta.md ;;  # seg–sáb 14:00, a partir de amanhã (Nei, 05/11/2026)
  previsao) SUF=previsao-do-dia; ROT="previsão do dia"; PROMPT_MD=roteiro-previsao.md ;;  # diário 10:00, último vídeo do canal de previsão (Nei, 15/10/2026)
  sul)    SUF=impacto-sul; ROT="impacto sul"; PROMPT_MD=roteiro-sul.md ;;  # diário 21:00, vídeos do dia do TikTok @temponosul (Nei, 07/11/2026)
  terremotos) SUF=terremotos; ROT="Terremoto grande"; PROMPT_MD=roteiro-terremotos.md ;;
  sismo-alerta) SUF="terremotos-alerta-${SISMO_ID:?SISMO_ID ausente}"; ROT="Terremoto grande alerta"; PROMPT_MD=roteiro-terremotos.md ;;
  *) echo "modo inválido: $MODO"; exit 2 ;;
esac
MOTOR=motor; [ "$MODO" = sul ] && MOTOR=motor-sul  # Impacto Sul tem motor próprio com micro clipes (Nei, 07/11/2026: "fazer a cópia e montar um motor novo")
GEO_BASE=geo-br.js
case "$MODO" in terremotos|sismo-alerta) MOTOR=motor-sismo; GEO_BASE=geo-mundo.js ;; esac
ED="${ED:-$RAIZ/edicoes/$DIA-$SUF}"; mkdir -p "$ED/pesquisa/bruto" "$ED/avatar"
if [ "$MOTOR" = motor-sismo ]; then
  EXISTENTE=$(python3 "$RAIZ/auto/sismos.py" --item "clima/$(basename "$ED")") || exit 1
  [ -z "$EXISTENTE" ] || { echo "edição já na fila do x3: item $EXISTENTE"; exit 0; }
fi
LOG="$ED/rodada.log"; exec >>"$LOG" 2>&1
# placar da máquina (~/projetos/wifi/scripts/rodada, 09/11/2026): início e fim de TODA rodada (publicado | sem_pauta | falhou | ocupado | ok),
# com a unidade do timer que chamou. Sem o comando (VPS6) não faz nada. RODADA_UNIDADE=teste-... nos ensaios. O trap grava "falhou"
# se a saída não passou por fim(); publicado só com URL do YouTube de verdade.
case "$MODO" in 24h) UNIDADE=clima24h-diario ;; previsao) UNIDADE=previsao-dia ;; *) UNIDADE="clima-$MODO" ;; esac
RODADA="$HOME/projetos/wifi/scripts/rodada"; UNIDADE="${RODADA_UNIDADE:-$UNIDADE}"; EDN="$(basename "$ED")"; FIM_GRAVADO=""
placar() { if [ -x "$RODADA" ]; then "$RODADA" "$@" || true; fi; }
fim() { FIM_GRAVADO=1; placar fim "$UNIDADE" "$1" --edicao "$EDN" "${@:2}"; }
trap 'rc=$?; [ -z "$FIM_GRAVADO" ] && placar fim "$UNIDADE" falhou --edicao "$EDN" --motivo "saída inesperada (código $rc)"' EXIT
placar inicio "$UNIDADE" "$EDN"
VAGA="$RAIZ/motor/vaga.sh"  # passos pesados na vaga da máquina (motor/vaga.sh → wifi/scripts/fila-vaga); 75 = máquina ocupada
exec 8>"$RAIZ/auto/.rodando"; if [ "${SEM_TRAVA:-}" = 1 ]; then echo "SEM_TRAVA=1: roda junto com outra rodada (piloto)"
elif [ "$MODO" = dia ] || [ "$MODO" = previsao ] || [ "$MODO" = sul ]; then :  # esperam a fonte fora da fila; pegam a trava no passo 0e (08/11/2026)
elif [ "$MODO" = semana ] || [ "$MODO" = alerta ] || [ "$MODO" = mundo ] || [ "$MODO" = dia ] || [ "$MODO" = previsao ] || [ "$MODO" = sul ]; then  # a de domingo espera (até 3 h) a outra rodada em vez de sumir calada
  flock -w "$({ [ "$MODO" = previsao ] || [ "$MODO" = alerta ] || [ "$MODO" = semana ]; } && echo 21600 || echo 10800)" 8 || { echo "outra rodada segurou a trava por horas"; fim ocupado --motivo "outra rodada do clima segurou a trava por horas"; exit 1; }  # a previsão (10:00) pega o clima 24h ainda no avatar: espera até 6 h
else flock -w 10800 8 || { echo "outra rodada segurou a trava por horas"; fim ocupado --motivo "outra rodada do clima segurou a trava por horas"; exit 1; }; fi  # uma por vez: espera a outra (Nei, 16/10/2026)
export PATH="$HOME/.local/bin:$HOME/.npm-global/bin:$PATH" DISPLAY="${DISPLAY:-:99}"
echo "=== $(date '+%F %T') $ROT $DIA"
grep -qx "$DIA$(case "$MODO" in semana|alerta|mundo|dia|previsao|sul|terremotos|sismo-alerta) echo " $MODO";; esac)" "$RAIZ/auto/pular.txt" 2>/dev/null && { echo "pulado (auto/pular.txt)"; fim sem_pauta --motivo "pulado (auto/pular.txt)"; exit 0; }
if [ "$MODO" = terremotos ]; then  # um Terremoto grande por dia (Nei, 08/12/2026): alerta do dia já na fila = sem diário
  JA=$(python3 "$RAIZ/auto/sismos.py" --alerta-do-dia "$DIA" 2>/dev/null || true)
  [ -n "$JA" ] && { echo "pulado: o terremoto de hoje já é $JA"; fim sem_pauta --motivo "um terremoto por dia: já saiu $JA"; exit 0; }
fi
BOT="$HOME/projetos/refazvideo/ferramentas/enviar_bot_v3.mjs"
DRY=""; [ "${SEM_BOT:-}" = 1 ] && DRY=--dry-run
DATA_BR=$(date -d "$DIA" +%d/%m/%Y)

avisar() {  # manda texto ao bot e sai; placar: código 0 = sem_pauta, senão falhou (ou o 3º argumento)
  echo "$1" > "$ED/aviso.txt"; rm -f "$ED/aviso.txt.envio-v3.json"
  node "$BOT" $DRY "$ED/aviso.txt" "$ROT · $DATA_BR
$1" || echo "falhou o envio do aviso"
  local r="${3:-}"; [ -n "$r" ] || { [ "${2:-1}" = 0 ] && r=sem_pauta || r=falhou; }
  fim "$r" --motivo "$(printf %s "$1" | tr '\n' ' ' | cut -c1-200)"
  echo "AVISO: $1"; exit "${2:-1}"
}
# máquina ocupada (a vaga não abriu a tempo, saída 75): avisa e sai limpo; refazer depois reaproveita o que já está na edição
ocupado() { avisar "máquina ocupada: $1 não pegou vaga a tempo (fila-vaga saiu 75); refazer com ${2:-auto/rodar.sh $DIA $MODO}" 0 ocupado; }
# a vaga gpu da máquina tem lugar e ninguém na fila? (sem fila-vaga instalada, sempre "livre")
gpu_livre() { local F="${VAGA_CMD:-$HOME/projetos/wifi/scripts/fila-vaga}"; [ -x "$F" ] || return 0
  "$F" --status --json 2>/dev/null | python3 -c 'import json,sys;g=json.load(sys.stdin)["classes"]["gpu"];sys.exit(0 if g["ocupadas"]<g["vagas"] and not g["esperando"] else 1)'; }

# 0. modelo = a edição mais recente do mesmo modo antes de hoje (a 1ª de domingo parte da última clima 24h)
modelo() { ls -d "$RAIZ"/edicoes/*-"$1" 2>/dev/null | grep -vx "$ED" | sort | while read -r p; do [ -f "$p/gerar_cena.py" ] && echo "$p"; done | tail -1; }  # pula edição que falhou cedo (pasta sem gerar_cena.py; alerta/semana 08/11)
PREV=$(modelo "$SUF")
[ "$MODO" != sismo-alerta ] || PREV=$(modelo terremotos)
[ -z "$PREV" ] && { [ "$MODO" = alerta ] || [ "$MODO" = semana ]; } && PREV=$(modelo semana)
[ -z "$PREV" ] && { [ "$MODO" = previsao ] || [ "$MODO" = sul ]; } && PREV=$(modelo clima-do-dia)
[ -z "$PREV" ] && PREV=$(modelo ultimas-24h)
[ -n "$PREV" ] && [ -f "$PREV/gerar_cena.py" ] || avisar "não achei a edição modelo (edicoes/*-ultimas-24h)"
[ -f "$ED/gerar_cena.py" ] || cp "$PREV/gerar_cena.py" "$ED/"
cp --update=none "$PREV/narrar.py" "$ED/"
[ ! -f "$PREV/avatar/retempo.py" ] || cp --update=none "$PREV/avatar/retempo.py" "$ED/avatar/"
echo "modelo: $PREV"

# 0b. Clima do DIA: a fonte da verdade é o boletim do meio-dia (baixado e transcrito pelo inemavox; o canal nunca é citado)
if [ "$MODO" = dia ]; then
  bash "$RAIZ/auto/boletim.sh" "$ED" "$DIA" > "$ED/pesquisa/boletim.log" 2>&1; RC=$?
  [ "$RC" = 3 ] && avisar "sem boletim de meteorologia hoje até as 17h; não saiu Clima do DIA" 0
  [ "$RC" = 75 ] && ocupado "o Whisper do boletim"
  [ "$RC" = 0 ] || avisar "falhou o boletim do dia: $(tail -1 "$ED/pesquisa/boletim.log")"
fi

# 0c. Previsão do Dia: a fonte da verdade é o último vídeo do canal de previsão (o canal nunca é citado)
if [ "$MODO" = previsao ]; then
  bash "$RAIZ/auto/fonte-previsao.sh" "$ED" "$DIA" > "$ED/pesquisa/fonte.log" 2>&1; RC=$?
  [ "$RC" = 3 ] && avisar "sem vídeo novo de previsão hoje até as 12h (nem de ontem); não saiu Previsão do Dia" 0
  [ "$RC" = 75 ] && ocupado "o Whisper da fonte da previsão"
  [ "$RC" = 0 ] || avisar "falhou a fonte da previsão: $(tail -1 "$ED/pesquisa/fonte.log")"
fi

# 0d. Impacto Sul: a fonte da verdade são os vídeos do dia do TikTok @temponosul (o perfil nunca é citado; Nei, 07/11/2026)
if [ "$MODO" = sul ]; then
  bash "$RAIZ/auto/fonte-sul.sh" "$ED" "$DIA" > "$ED/pesquisa/fonte.log" 2>&1; RC=$?
  [ "$RC" = 3 ] && avisar "nenhum vídeo de meteorologia do Sul publicado hoje; não saiu Impacto Sul" 0
  [ "$RC" = 75 ] && ocupado "o Whisper das fontes do Impacto Sul"
  [ "$RC" = 0 ] || avisar "falhou a fonte do Impacto Sul: $(tail -1 "$ED/pesquisa/fonte.log")"
fi

# 0e. Clima do DIA, Previsão e Impacto Sul esperam a fonte (boletim até 17h, vídeo de previsão até 12h) FORA da fila e só
#     agora entram nela. Antes seguravam a vez horas esperando e travavam as outras rodadas (Nei, 08/11/2026)
if [ "${SEM_TRAVA:-}" != 1 ] && { [ "$MODO" = dia ] || [ "$MODO" = previsao ] || [ "$MODO" = sul ]; }; then
  echo "$(date +%T) fonte pronta; entrando na fila"
  flock -w 21600 8 || { echo "outra rodada segurou a trava por horas"; fim ocupado --motivo "outra rodada do clima segurou a trava por horas"; exit 1; }
  echo "$(date +%T) vez pega"
fi

# 1. coleta (só APIs gratuitas de clima liberadas: INMET, INPE, NOAA, CEMADEN, Open-Meteo, NASA GIBS); o Clima no Mundo não usa a coleta do Brasil
# REUSAR_ROTEIRO=1 com a cena pronta: não recoleta (refazer a coleta mudaria os números que a cena já usa e gasta até 50 min)
if [ "${REUSAR_ROTEIRO:-}" = 1 ] && [ -s "$ED/video.mp4" ] && [ -s "$ED/sat/web/ir_tempos.json" ]; then echo "reusando coleta e satélite da edição"
elif [ "$MODO" != mundo ] && [ "$MOTOR" != motor-sismo ]; then
timeout 1200 python3 "$RAIZ/coleta/ultimas24h.py" "$ED/pesquisa/bruto" > "$ED/pesquisa/coleta.log" 2>&1 || echo "coleta com erro (ver pesquisa/coleta.log)"
AGORA=$(date -u +%Y-%m-%dT%H:00); ONTEM=$(date -u -d "-24 hour" +%Y-%m-%dT%H:00); BASE=$(date -u -d "$DIA -1 day" +%Y-%m-%dT17:30)
timeout 1800 python3 "$RAIZ/coleta/satelite_gibs.py" "$ED" --base "$BASE" --de "$ONTEM" --ate "$AGORA" --passo 30 --bbox=-76,-35,-33,7 > "$ED/pesquisa/sat.log" 2>&1 \
  || avisar "falhou o satélite (NASA GIBS): $(tail -1 "$ED/pesquisa/sat.log")"
fi
if [ "$MODO" = semana ] || [ "$MODO" = alerta ]; then  # dia 1 = amanhã
  timeout 1800 python3 "$RAIZ/coleta/previsao15d.py" "$ED" --dia "$DIA" > "$ED/pesquisa/prev15.log" 2>&1 \
    || avisar "falhou a previsão de 15 dias (Open-Meteo): $(tail -1 "$ED/pesquisa/prev15.log")"
fi

if [ "$MOTOR" = motor-sismo ] && ! { [ "${REUSAR_ROTEIRO:-}" = 1 ] && [ -s "$ED/video.mp4" ]; }; then
  timeout 120 python3 "$RAIZ/auto/sismos.py" --coletar "$ED/pesquisa/bruto" > "$ED/pesquisa/coleta.log" 2>&1 \
    || avisar "falhou a coleta USGS: $(tail -1 "$ED/pesquisa/coleta.log")"
  # sem fato novo relevante desde o último Terremoto grande publicado = não sai no dia (Nei, 09/12/2026); SISMO_FORCAR=1 ignora
  if [ "$MODO" = terremotos ] && [ "${SISMO_FORCAR:-}" != 1 ]; then
    python3 "$RAIZ/auto/sismos.py" --pauta "$ED" > "$ED/pesquisa/pauta.log" 2>&1; RC=$?
    [ "$RC" = 3 ] && avisar "sem terremoto novo relevante: $(tail -1 "$ED/pesquisa/pauta.log"). Nada publicado hoje." 0
    [ "$RC" = 0 ] || avisar "falhou a checagem da pauta: $(tail -1 "$ED/pesquisa/pauta.log")"
  fi
fi

# 2. pesquisa + roteiro + cena + versão mapa pelo Claude (assinatura, claude -p)
if [ "${REUSAR_ROTEIRO:-}" = 1 ] && [ -s "$ED/falas.json" ] && [ -s "$ED/video.mp4" ]; then
  echo "reusando falas.json e video.mp4 da edição"
else
  rm -f "$ED/ERRO.txt" "$ED/OCUPADO.txt" "$ED/SEM_PAUTA.txt" "$ED/falas.json" "$ED/yt.txt" "$ED/video.mp4"
  PROMPT=$(sed -e "s|{MODO}|$MODO|g" -e "s|{SISMO_ID}|${SISMO_ID:-}|g" -e "s|{ED}|$ED|g" -e "s|{PREV}|$PREV|g" -e "s|{RAIZ}|$RAIZ|g" -e "s|{DATA_BR}|$DATA_BR|g" -e "s|{DIA}|$DIA|g" "$RAIZ/auto/$PROMPT_MD")
  ( cd "$ED" && timeout 10800 python3 "$RAIZ/auto/ia-agente.py" "roteiro_$MODO" "$PROMPT" --permission-mode bypassPermissions \
      --add-dir "$RAIZ" > "$ED/claude.log" 2>&1 ) || echo "claude -p saiu com erro"
  # login do Claude vencido no meio da rodada (04/11/2026: "OAuth session expired" derrubou o Clima do dia e o Mundo):
  # espera 5 min (outra sessão renova o login) e tenta uma vez mais
  if [ ! -s "$ED/falas.json" ] && grep -q -i -E "authenticate|oauth|login" "$ED/claude.log"; then
    echo "claude -p sem login; nova tentativa em 5 min"; sleep 300
    ( cd "$ED" && timeout 10800 python3 "$RAIZ/auto/ia-agente.py" "roteiro_$MODO" "$PROMPT" --permission-mode bypassPermissions \
        --add-dir "$RAIZ" > "$ED/claude.log" 2>&1 ) || echo "claude -p saiu com erro (2ª tentativa)"
  fi
  # o narrar.py (voz local) e o montar.sh (render) do claude -p passam pela vaga da máquina; sem vaga a tempo ele grava OCUPADO.txt e para.
  # GPU ocupada não é fim de rodada (14/11/2026: a captura do curso agentes-do-zero segurou a vaga das 04:45 às 06:16 e a voz do
  # 24h desistiu às 06:10): roteiro e cena já estão prontos, então espera a vaga liberar (até 40 min) e retoma só da versão mapa, 2× no máximo
  for TENT in 2 3; do
    [ -f "$ED/OCUPADO.txt" ] && [ -s "$ED/falas.json" ] && [ -s "$ED/gerar_cena.py" ] || break
    echo "$(date +%T) GPU ocupada ($(head -c 150 "$ED/OCUPADO.txt" | tr '\n' ' ')); tentativa $TENT/3 quando a vaga liberar"
    for _ in $(seq 80); do gpu_livre && break; sleep 30; done
    mv "$ED/OCUPADO.txt" "$ED/OCUPADO-$((TENT-1)).txt"
    RETOMA="RETOMADA (tentativa $TENT de 3): a pesquisa, o falas.json e o gerar_cena.py desta edição já estão prontos; a tentativa anterior parou só porque a vaga gpu da máquina estava ocupada (ver OCUPADO-$((TENT-1)).txt). NÃO refaça a pesquisa nem o roteiro: confira rápido que falas.json e gerar_cena.py estão completos e faça do passo da versão mapa (narrar.py na vaga) em diante, até o fim, seguindo o pedido original abaixo. As regras de OCUPADO.txt e ERRO.txt continuam valendo.

$PROMPT"
    ( cd "$ED" && timeout 10800 python3 "$RAIZ/auto/ia-agente.py" "roteiro_$MODO" "$RETOMA" --permission-mode bypassPermissions \
        --add-dir "$RAIZ" > "$ED/claude-retoma$TENT.log" 2>&1 ) || echo "claude -p (retomada $TENT) saiu com erro"
  done
  [ -f "$ED/OCUPADO.txt" ] && ocupado "a voz/render da versão mapa (claude -p: $(head -c 150 "$ED/OCUPADO.txt" | tr '\n' ' '))"
  [ -f "$ED/SEM_PAUTA.txt" ] && avisar "sem terremoto novo relevante (roteirista): $(head -c 300 "$ED/SEM_PAUTA.txt"). Nada publicado hoje." 0
  [ -f "$ED/ERRO.txt" ] && avisar "o roteiro não saiu: $(head -c 400 "$ED/ERRO.txt")"
fi
for f in falas.json yt.txt video.mp4 tempos.json; do
  [ -s "$ED/$f" ] || avisar "faltou $f depois do claude -p ($(tail -c 300 "$ED/claude.log"))"
done
# portão de tom/CTA (Nei, 11/10/2026): "você", nunca "tu"; CTA só o inema.club, sem "segue o canal"
TOM=$(grep -o -i -w -E "tu|teu|tua|teus|tuas|ti|contigo|segue o canal|se inscreve|inscreva-se|por sorte|felizmente|ainda bem|boa notícia|melhor" "$ED/falas.json" "$ED/gerar_cena.py" | sort -u | head -5 | tr '\n' ' ')
[ -n "$TOM" ] && avisar "roteiro reprovado no tom/CTA (usar 'você'; CTA só inema.club): $TOM"
# portão da palavra morte (Nei, 15/10/2026: "não pode usar palavra morte", os vídeos que falaram tiveram pouca entrega): usar "vítimas"
MORTE=$(grep -o -i -w -E "mort[eoa]s?|morreu|morreram|morrem|morrer|óbitos?|falecid[oa]s?|faleceu|faleceram" "$ED/falas.json" "$ED/gerar_cena.py" "$ED/yt.txt" 2>/dev/null | sort -u | head -5 | tr '\n' ' ')
[ -n "$MORTE" ] && avisar "roteiro reprovado: palavra proibida (morte/morto/morreu; usar 'vítimas'): $MORTE"
# portão visual do Impacto Sul (Nei, 13/11/2026: "o original tinha vídeos melhores que você não colocou", "a imagem vale mais
# do que qualquer coisa", "tem de verificar"): >= 75% de imagem real, toda cena forte do inventário usada, mapa cheio <= 6 s.
# Reprovou: uma rodada de correção pelo claude -p; reprovou de novo: aviso no v3 e não publica.
if [ "$MODO" = sul ]; then
  if ! GATE=$(python3 "$RAIZ/motor-sul/conferir_visual.py" "$ED" 2>&1); then
    echo "portão visual reprovou: $GATE"
    ( cd "$ED" && timeout 5400 python3 "$RAIZ/auto/ia-agente.py" ajuste_visual "Na pasta $ED (Impacto Sul), o portão visual reprovou:
$GATE
Siga o item 3c de $RAIZ/auto/roteiro-sul.md: olhe os quadros de TODOS os fonte/vN/frames (Read), complete cenas/inventario.json, recorte em micro clipe toda cena com nota >= 4 que faltou, troque trechos de mapa/satélite em tela cheia por essas cenas (o lugar vai no painel/pino por cima ou num mapa de no máximo 3 s) e rode python3 gerar_cena.py, depois 'cd $RAIZ && GEO=geo-br.js motor-sul/montar.sh $ED' e python3 $RAIZ/motor-sul/conferir_visual.py $ED até aprovar. Não mude falas, números nem yt.txt. Não publique nada." \
        --permission-mode bypassPermissions --add-dir "$RAIZ" > "$ED/claude-visual.log" 2>&1 ) || echo "claude -p (visual) saiu com erro"
    GATE=$(python3 "$RAIZ/motor-sul/conferir_visual.py" "$ED" 2>&1) || avisar "Impacto Sul reprovado no portão visual (imagem real), não publicado: $(echo "$GATE" | tail -4 | tr '\n' ' ')"
  fi
  echo "portão visual: $(echo "$GATE" | head -1)"
fi

# 2b. PREVIA=1: manda ao bot a versão com FOTO do avatar enquanto o estúdio gera o avatar de verdade (Nei, 13/10/2026)
if [ "${PREVIA:-}" = 1 ]; then
  if RENDER_ESPERA_MIN="${RENDER_ESPERA_MIN:-30}" bash "$VAGA" render eventosextremospub-previa bash "$RAIZ/auto/previa.sh" "$ED" > "$ED/previa.log" 2>&1; then  # na vaga render (encode + compor_avatar)
    rm -f "$ED/video-previa.mp4.envio-v3.json"
    node "$BOT" $DRY "$ED/video-previa.mp4" "$ROT · $DATA_BR · PRÉVIA com foto do avatar (o avatar de verdade está sendo feito no estúdio; a versão final chega depois)
$(head -1 "$ED/yt.txt")" || echo "falhou o envio da prévia"
  else echo "prévia falhou: $(tail -2 "$ED/previa.log")"; fi
fi

# 3. avatar do Nei (estúdio HeyGen). SÓ PUBLICA COM AVATAR (Nei, 05/11/2026: "os vídeos eventosextremos têm de sair com
#    avatar; se não sair por erro ou espera, tem de ser avisado no v3"). Sem avatar: aviso vermelho no v3 com o motivo e a
#    versão mapa em anexo, e NÃO publica. Avatar demorando: aviso no v3 a cada hora de espera.
V="$ED/video-avatar.mp4"; NOTA=""
# solta a trava enquanto o HeyGen gera: a próxima rodada já começa; os renders fazem fila no .render.lock (Nei, 16/10/2026)
[ "${SEM_TRAVA:-}" = 1 ] || flock -u 8
cena_canto() {  # a fala do avatar é mais rápida que a narração: se o gerar_cena.py reprovar com os tempos do avatar,
  # o mesmo Claude que escreveu a cena ajusta só os tempos e limites (uma vez), sem mudar fala nem números
  ( cd "$ED" && python3 gerar_cena.py --canto ) >> "$ED/avatar.log" 2>&1 && { visual_canto; return $?; }
  local erro; erro=$(grep -h -E "Error|ERRO" "$ED/avatar.log" | tail -1 | cut -c1-300)
  echo "gerar_cena.py --canto reprovou ($erro); o claude -p ajusta os tempos" >> "$ED/avatar.log"
  ( cd "$ED" && timeout 2400 python3 "$RAIZ/auto/ia-agente.py" ajuste_tempos_avatar "Na pasta $ED, 'python3 gerar_cena.py --canto' falhou com: $erro
A fala do avatar (avatar/tempos.json) é mais rápida que a narração (tempos.json), então algum intervalo ficou curto. Ajuste SÓ tempos, durações e limites no gerar_cena.py (ex.: começar uma imagem uma palavra antes, encurtar um contador, afrouxar um assert de duração mínima para 0,8 s), sem mudar falas, números, fontes nem textos. Rode 'python3 gerar_cena.py' (sem --canto) e 'python3 gerar_cena.py --canto' até os dois passarem sem erro. NUNCA tire do vídeo um clipe/cena com nota >= 4 de cenas/inventario.json (Nei, 15/11/2026: em 14/11 o ajuste tirou o granizo na mão): se não cabe, encurte cada cena para 2,5 s, corte ilustração/mapa/satélite ou leve a cena para a fala vizinha (pergunta ou CTA). Se existir $RAIZ/motor-sul/conferir_visual.py e esta for Impacto Sul, rode 'python3 $RAIZ/motor-sul/conferir_visual.py $ED' depois do --canto até aprovar. Não renderize nem publique nada." \
      --permission-mode bypassPermissions --add-dir "$RAIZ" > "$ED/claude-canto.log" 2>&1 ) || true
  ( cd "$ED" && python3 gerar_cena.py --canto ) >> "$ED/avatar.log" 2>&1 || return 1
  visual_canto
}
visual_canto() {  # Impacto Sul: o portão visual roda de novo na versão COM AVATAR (a publicada). Em 14/11 o ajuste do --canto
  # tirou o granizo na mão e a chuva forte depois do portão ter aprovado a versão mapa (Nei, 15/11/2026: "a seleção das
  # imagens está falhando, temos que ter as impactantes"). Reprovou: uma correção pelo claude -p; de novo: aviso e não publica.
  [ "$MODO" = sul ] || return 0
  local g; g=$(python3 "$RAIZ/motor-sul/conferir_visual.py" "$ED" 2>&1) && { echo "portão visual (avatar): $(echo "$g" | head -1)" >> "$ED/avatar.log"; return 0; }
  echo "portão visual (avatar) reprovou: $g" >> "$ED/avatar.log"
  ( cd "$ED" && timeout 2400 python3 "$RAIZ/auto/ia-agente.py" ajuste_visual_avatar "Na pasta $ED (Impacto Sul, versão com avatar, layout canto), o portão visual reprovou:
$g
O avatar fala mais rápido que a narração e cenas fortes saíram do vídeo. Edite o gerar_cena.py para que TODA cena com nota >= 4 de cenas/inventario.json entre na versão --canto (cada uma com pelo menos 2,5 s; para caber, encurte ou tire ilustração, mapa e satélite, ou ponha a cena na fala vizinha, inclusive na pergunta e no CTA). Não mude falas, números, fontes nem yt.txt. Rode 'python3 gerar_cena.py --canto' e 'python3 $RAIZ/motor-sul/conferir_visual.py $ED' até aprovar. Não renderize nem publique nada." \
      --permission-mode bypassPermissions --add-dir "$RAIZ" > "$ED/claude-visual-canto.log" 2>&1 ) || true
  ( cd "$ED" && python3 gerar_cena.py --canto ) >> "$ED/avatar.log" 2>&1 \
    && g=$(python3 "$RAIZ/motor-sul/conferir_visual.py" "$ED" 2>&1) && return 0
  avisar "Impacto Sul reprovado no portão visual da versão COM AVATAR (cena forte fora), não publicado: $(echo "$g" | tail -4 | tr '\n' ' ')"
}
VIGIA=""
if [ "${SEM_AVATAR:-}" != 1 ] && [ -z "$DRY" ]; then
  ( for h in 1 2 3 4; do sleep 3600; [ -s "$ED/avatar/avatar.mp4" ] && exit 0
      echo "$ROT $DATA_BR: o avatar está na fila do HeyGen há ${h} h; o vídeo só sai com avatar e vai assim que ele chegar." > "$ED/aviso-espera.txt"
      rm -f "$ED/aviso-espera.txt.envio-v3.json"; node "$BOT" "$ED/aviso-espera.txt" "⏳ $ROT · $DATA_BR · esperando o avatar há ${h} h" > /dev/null 2>&1
    done ) & VIGIA=$!
fi
if [ "${SEM_AVATAR:-}" != 1 ] && bash "$RAIZ/auto/avatar.sh" "$ED" "EVX-$DIA-$SUF${AV_SUF:-}" > "$ED/avatar.log" 2>&1 \
   && python3 "$RAIZ/motor/pausa_pergunta.py" "$ED" --avatar >> "$ED/avatar.log" 2>&1 \
   && cena_canto \
   && ( cd "$RAIZ" && GEO="$GEO_BASE" LAYOUT=canto "$MOTOR/compor_avatar.sh" "$ED" "$V" > "$ED/build-avatar.log" 2>&1 ); then
  [ -n "$VIGIA" ] && kill "$VIGIA" 2>/dev/null
  echo "vídeo com avatar ok"
else
  RC_AV=$?  # 75 = retempo (avatar.sh) ou render (compor_avatar.sh) sem vaga a tempo: máquina ocupada, não "sem avatar"
  [ -n "$VIGIA" ] && kill "$VIGIA" 2>/dev/null
  [ "$RC_AV" = 75 ] && ocupado "o retempo/render do vídeo com avatar" "REUSAR_ROTEIRO=1 auto/rodar.sh $DIA $MODO (mesmo roteiro; o avatar já baixado é reaproveitado)"
  V="$ED/video.mp4"
  if [ "${SEM_AVATAR:-}" = 1 ]; then NOTA="(teste sem avatar)"
  else
    MOTIVO=$(grep -h -E "ERRO|Error|falhou" "$ED/avatar.log" "$ED/build-avatar.log" 2>/dev/null | tail -1 | cut -c1-250)
    NOTA="(sem avatar: ${MOTIVO:-motivo não registrado, ver avatar.log})"
  fi
  echo "avatar falhou $NOTA"
  if [ "${SEM_AVATAR:-}" != 1 ] && [ -z "$DRY" ]; then
    rm -f "$ED/video.mp4.envio-v3.json"
    node "$BOT" "$ED/video.mp4" "🔴 $ROT · $DATA_BR · SEM AVATAR — NÃO publiquei no lives10.
Motivo: ${MOTIVO:-não registrado (ver $ED/avatar.log)}
Em anexo a versão só com mapa. Para publicar assim ou refazer com o avatar, me peça no terminal." || echo "falhou o aviso de sem avatar"
    if [ "${SEM_GIT:-}" != 1 ]; then
      ( cd "$RAIZ" && git add -- "edicoes/$DIA-$SUF/falas.json" "edicoes/$DIA-$SUF/gerar_cena.py" "edicoes/$DIA-$SUF/yt.txt" 2>/dev/null \
        && git -c user.name=inematds -c user.email=inematds@gmail.com commit -qm "$ROT $DATA_BR: sem avatar, não publicado ($MOTIVO)" \
        && git pull -q --rebase --autostash && git push -q ) || echo "git falhou"
    fi
    fim falhou --motivo "sem avatar, não publicado: $(printf %s "${MOTIVO:-não registrado}" | cut -c1-180)"
    echo "=== fim sem avatar $(date '+%F %T')"; exit 5
  fi
  # o montar.sh deixa a versão mapa em ~-17 LUFS: sobe para -14 (padrão do YouTube) antes de publicar
  I0=$(ffmpeg -nostats -i "$ED/video.mp4" -af ebur128 -f null - 2>&1 | grep -A1 Integrated | grep -o -- '-[0-9.]*' | tail -1)
  [ -n "$I0" ] && ffmpeg -v error -y -i "$ED/video.mp4" -c:v copy -af "volume=$(python3 -c "print(round(-14-($I0),2))")dB,alimiter=limit=0.89" \
      -c:a aac -b:a 192k "$ED/video-14.mp4" && V="$ED/video-14.mp4"
fi
LUFS=$(ffmpeg -nostats -i "$V" -af ebur128 -f null - 2>&1 | grep -A1 "Integrated" | grep -o -- '-\?[0-9.]* LUFS' | tail -1)
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" | cut -d. -f1)
echo "vídeo: $V · ${DUR}s · $LUFS"
# portão de duração (Nei, 16/10/2026): reel 9:16 NUNCA chega a 3 min; plano ≤ 2:40 (160 s), tolera passar um pouco
[ "$MODO" != sismo-alerta ] && [ "${DUR:-0}" -ge 180 ] && avisar "vídeo reprovado: ${DUR}s (reel 9:16 não pode chegar a 3 min; plano ≤ 2:40)"
[ "${DUR:-0}" -gt 160 ] && echo "atenção: ${DUR}s passou do plano de 2:40 (ainda < 3 min)"

# 4. lives10 (Short: título com #Shorts, sem thumb) + bot v3 sempre
TIT="$(head -1 "$ED/yt.txt" | cut -c1-88) #Shorts"
CTX="Short diário 'Clima 24 h' do INEMA com Nei Maldaner: o clima no Brasil nas últimas 24 horas e o que vem hoje, $DATA_BR. Dados com fonte na tela. Escreva 'mensagem de texto', nunca 'SMS'. Curso gratuito em https://inema.club."
[ "$MODO" = semana ] && CTX="Short de domingo 'Previsão da semana + 15 dias' do INEMA com Nei Maldaner: o que vem no clima do Brasil de segunda a domingo e a tendência de 15 dias (tendência pode mudar), a partir de $DATA_BR. Dados com fonte na tela (Open-Meteo, INMET). Escreva 'mensagem de texto', nunca 'SMS'. Curso gratuito em https://inema.club."
[ "$MODO" = dia ] && CTX="Short diário 'Clima do DIA' do INEMA com Nei Maldaner: a situação do tempo hoje no Brasil e o que vem nos próximos dias, $DATA_BR. Não citar nenhum canal, apresentador ou vídeo de origem. Dados com fonte na tela. Escreva 'mensagem de texto', nunca 'SMS'. Curso gratuito em https://inema.club."
[ "$MODO" = previsao ] && CTX="Short diário 'Previsão do Dia' do INEMA com Nei Maldaner: a previsão do tempo para hoje e os próximos dias no Brasil, $DATA_BR. Não citar nenhum canal, meteorologista, apresentador ou vídeo de origem. Dados com fonte na tela. Escreva 'mensagem de texto', nunca 'SMS'. Curso gratuito em https://inema.club."
[ "$MODO" = sul ] && CTX="Short diário 'Impacto Sul' do INEMA com Nei Maldaner: o que de mais forte aconteceu hoje no tempo do Sul do Brasil (RS, SC, PR) e o que vem nas próximas horas e dias, $DATA_BR. Não citar nenhum canal, perfil, meteorologista ou vídeo de origem. Dados com fonte na tela. Escreva 'mensagem de texto', nunca 'SMS'. Curso gratuito em https://inema.club."
[ "$MODO" = mundo ] && CTX="Short diário 'Clima no Mundo' do INEMA com Nei Maldaner: os eventos de clima e desastres naturais mais graves do mundo nos últimos 7 dias, até $DATA_BR. Dados com fonte na tela. Curso gratuito em https://inema.club."
QUANDO=fila; CAPA_OP=()
if [ "$MOTOR" = motor-sismo ]; then
  CAPA_OP=(--sem-capa)
  CTX="Terremoto grande, série sísmica INEMA com avatar do Nei. Dados oficiais USGS, magnitude, profundidade, ShakeMap/PAGER quando disponíveis. PAGER é estimativa de exposição, nunca vítimas confirmadas. $DATA_BR."
  QUANDO=$(python3 "$RAIZ/auto/sismos.py" --quando)
fi
URL=""; ITEM_X3=""
if [ "${SEM_YT:-}" != 1 ] && [ -z "$DRY" ]; then
  # Entrega à fila; espera curta só para consultar o estado, nunca para declarar falha por atraso.
  timeout 2600 "$HOME/projetos/yt-pub-x3/yt-pub-x3" enviar-arquivo "$V" --canal lives10 --titulo "$TIT" --contexto "$CTX" \
      --contexto-arquivo "$ED/yt.txt" --quando "$QUANDO" "${CAPA_OP[@]}" --origem "clima/$DIA-$SUF" --esperar 0 > "$ED/publicar.log" 2>&1
  ITEM_X3=$(sed -nE 's/.*na fila: item ([0-9]+).*/\1/p' "$ED/publicar.log" | head -1)
  ID=$(grep -o 'watch?v=[A-Za-z0-9_-]*' "$ED/publicar.log" | tail -1 | cut -d= -f2)
  [ -n "$ID" ] && { URL="https://www.youtube.com/shorts/$ID"; echo "$ID" > "$ED/youtube-lives10.txt"; }
fi
if [ -n "$URL" ]; then ST="✅ JÁ PUBLICADO no lives10: $URL (Instagram/TikTok pela fila do x3)"
elif [ -n "$ITEM_X3" ]; then ST="Na fila do x3: item $ITEM_X3 (aguardando publicação)"
elif [ "${SEM_YT:-}" = 1 ] || [ -n "$DRY" ]; then ST="(sem YouTube nesta rodada)"
else ST="⚠ NÃO publicou no lives10: $(grep -h -i 'erro\|error\|quota\|limit' "$ED/publicar.log" | tail -1 | cut -c1-200)"; fi
if :; then  # todo vídeo de clima vai ao v3, publicado ou não (Nei, 08/11/2026: "me manda sempre os do clima para o v3"; antes, 06/11: só se der erro)
  rm -f "$V.envio-v3.json"
  node "$BOT" $DRY "$V" "$([ -n "$URL" ] && echo "✅ JÁ PUBLICADO · ")$ROT · $DATA_BR · ${DUR}s $NOTA
$ST
$(tail -n +2 "$ED/yt.txt" | head -c 600)" || echo "falhou o envio ao bot"
fi
echo "$ST"

# 4b. Instagram + TikTok eventos.extremos pelo metritds (Nei, 04/11 e 05/11/2026: sempre com avatar, publica sozinho;
#     nunca no inema.tds); SEM_TIKTOK=1 pula
#     Com YouTube, as redes saem da fila do x3; metritds só numa rodada manual com SEM_YT=1
if [ "${SEM_YT:-}" = 1 ] && [ "${SEM_TIKTOK:-}" != 1 ] && [ -z "$DRY" ] && [ "$V" = "$ED/video-avatar.mp4" ]; then
  bash "$RAIZ/auto/metritds.sh" "$ED" "$V" > /dev/null 2>&1 && echo "Instagram/TikTok agendados (metritds)" || echo "⚠ metritds não agendou (ver $ED/metritds.log)"
fi

# 5. git (autor inematds); arquivos pesados e gerados ficam fora pelo .gitignore
if [ "${SEM_GIT:-}" != 1 ] && [ -z "$DRY" ]; then
  cd "$RAIZ"
  ARQ=()
  for f in falas.json gerar_cena.py narrar.py tempos.json yt.txt youtube-lives10.txt metritds.txt metritds-texto.txt avatar/fala.txt avatar/retempo.py avatar/tempos.json \
           avatar/video_id.txt avatar/APROVADO_HEYGEN fonte/video_id.txt fonte/video_info.txt pesquisa/noticias.md pesquisa/boletim.md pesquisa/dados.md pesquisa/proposta.md pesquisa/bruto/resumo.json pesquisa/bruto/previsao7d.json om/prev15_resumo.json; do
    p="edicoes/$DIA-$SUF/$f"; [ -f "$p" ] && ! git check-ignore -q "$p" && ARQ+=("$p")
  done
  git add -- "${ARQ[@]}" && git -c user.name=inematds -c user.email=inematds@gmail.com commit -qm "$ROT $DATA_BR (rodada automática): $ST" \
    && { git pull -q --rebase --autostash && git push -q && echo "push ok"; } || echo "git falhou"
fi
# placar: publicado só com URL do YouTube de verdade (código 0 ≠ publicou)
if [ -n "$URL" ]; then fim publicado --url "$URL"
elif [ -n "$ITEM_X3" ]; then fim ok --motivo "x3 pendente: item $ITEM_X3"
elif [ "${SEM_YT:-}" = 1 ] || [ -n "$DRY" ]; then fim ok --motivo "ensaio sem YouTube (SEM_YT/SEM_BOT) $NOTA"
else fim falhou --motivo "não publicou no lives10: $(grep -h -i 'erro\|error\|quota\|limit' "$ED/publicar.log" 2>/dev/null | tail -1 | cut -c1-150)"; fi
echo "=== fim $(date '+%F %T')"
