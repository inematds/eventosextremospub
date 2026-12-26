#!/usr/bin/env python3
"""audio_final.py <video.mp4> [--so-medir] — acerta e confere o áudio do arquivo que vai ao ar (22/12/2026).

Confere imagem e som do arquivo INTEIRO já montado; se o volume ou o pico estiverem fora, corrige só o áudio (o vídeo é copiado) e mede
o resultado de novo. Só troca o arquivo quando a medição do novo passa. Alvo: -14 LUFS (aceita de -15 a -13) e pico
verdadeiro até -1 dBTP.
Sai 0 = dentro do padrão · 3 = reprovado (fora do padrão, sem som, sem imagem ou arquivo com erro): quem chama NÃO publica.

Por que existe: a mixagem fora do volume ou com pico estourado foi anotada em todos os 21 primeiros dias de dezembro, e
cada edição era corrigida à mão. Rodar depois da ÚLTIMA recodificação: medir antes não vale para o arquivo publicado.
"""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

ALVO, PICO = -14.0, -1.5
MINIMO, MAXIMO, PICO_MAX = -15.0, -13.0, -1.0


class Reprovado(Exception):
    pass


def rodar(cmd, timeout=900):
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace', timeout=timeout)
    if r.returncode:
        raise Reprovado(f"ffmpeg saiu {r.returncode}: {(r.stderr or r.stdout).strip().splitlines()[-1:] or ['sem mensagem']}")
    return r


def duracao_do_audio(arq):
    """(segundos, amostras por segundo) da trilha de áudio."""
    r = rodar(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=duration,sample_rate:format=duration',
               '-of', 'json', str(arq)], 60)
    d = json.loads(r.stdout or '{}')
    if not d.get('streams'):
        raise Reprovado('o arquivo não tem áudio')
    s = d['streams'][0]
    return float(s.get('duration') or d['format']['duration']), int(s['sample_rate'])


def medir(arq):
    """Volume e pico do arquivo inteiro. Erro de decodificação ou leitura pela metade reprova (nunca mede um pedaço)."""
    dur, taxa = duracao_do_audio(arq)
    # o astats conta as amostras que entraram; o progresso do ffmpeg não serve (o loudnorm segura os 3 s finais)
    r = rodar(['ffmpeg', '-hide_banner', '-nostats', '-xerror', '-err_detect', 'explode', '-i', str(arq), '-map', '0:a:0', '-af',
               'astats=measure_perchannel=none:measure_overall=Number_of_samples,'
               f'loudnorm=I={ALVO}:TP={PICO}:LRA=11:print_format=json', '-f', 'null', '-'])
    lido = max([int(x) for x in re.findall(r'Number of samples: (\d+)', r.stderr)] or [0]) / taxa
    if lido < dur * 0.98 - 0.2:
        raise Reprovado(f'só {lido:.1f} s de {dur:.1f} s do áudio foram lidos')
    m = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    if not math.isfinite(float(m['input_i'])) or float(m['input_i']) < -60:
        raise Reprovado('áudio sem som')
    return m


def conferir_video(arq):
    """Decodifica a imagem inteira: quadro corrompido ou arquivo sem vídeo reprova (o áudio pode estar perfeito).
    O ffmpeg disfarça o defeito e sai 0, então valem também o que ele escreve e a conta de quadros."""
    r = rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=nb_frames', '-of', 'json', str(arq)], 60)
    s = json.loads(r.stdout or '{}').get('streams')
    if not s:
        raise Reprovado('o arquivo não tem imagem')
    r = rodar(['ffmpeg', '-v', 'error', '-nostats', '-progress', 'pipe:1', '-xerror', '-err_detect', 'explode', '-i', str(arq),
               '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'null', '-'])
    if re.search(r'error while decoding|corrupt|conceal|invalid data|missing reference|decode_slice|no frame|non-existing|left block', r.stderr, re.I):
        raise Reprovado(f'imagem com defeito: {r.stderr.strip().splitlines()[0][:160]}')
    lidos, total = max([int(x) for x in re.findall(r'^frame=\s*(\d+)', r.stdout, re.M)] or [0]), int(s[0].get('nb_frames') or 0)
    if lidos < total - 2:
        raise Reprovado(f'só {lidos} de {total} quadros da imagem foram lidos')


def dentro(m):
    return MINIMO <= float(m['input_i']) <= MAXIMO and float(m['input_tp']) <= PICO_MAX


def texto(m):
    return f"{float(m['input_i']):.1f} LUFS, pico {float(m['input_tp']):.1f} dBTP"


def corrigir(arq, ganho, pico, saida):
    """Sobe ou desce tudo por igual (dB) e segura só os picos; o vídeo passa intacto. Limita em 192 kHz para enxergar o pico
    verdadeiro. O loudnorm não serve aqui: sem folga de pico ele muda de modo e para em ~-16 LUFS (22 e 23/12/2026)."""
    af = f"aresample=192000,volume={ganho:.2f}dB,alimiter=limit={10 ** (pico / 20):.4f}:attack=5:release=50:level=false:latency=true,aresample=48000"
    rodar(['ffmpeg', '-v', 'error', '-y', '-xerror', '-i', str(arq), '-map', '0:v?', '-map', '0:a:0', '-c:v', 'copy', '-af', af,
           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(saida)])


def main(argv):
    arq = Path(argv[0])
    so_medir = '--so-medir' in argv
    conferir_video(arq)
    antes = medir(arq)
    if dentro(antes):
        print(f'áudio ok: {texto(antes)}')
        return 0
    if so_medir:
        raise Reprovado(f'fora do padrão: {texto(antes)}')
    novo = arq.with_name(f'.{arq.stem}.audio{arq.suffix}')
    try:
        ganho, pico = ALVO - float(antes['input_i']), PICO
        for _ in range(4):  # segurar o pico tira um pouco de volume e o AAC passa um pouco do pico: cada volta compensa o que faltou
            corrigir(arq, ganho, pico, novo)
            depois = medir(novo)
            if dentro(depois):
                conferir_video(novo)
                os.replace(novo, arq)
                print(f'áudio corrigido: {texto(depois)} (estava em {texto(antes)})')
                return 0
            ganho += ALVO - float(depois['input_i'])
            if float(depois['input_tp']) > PICO_MAX:
                pico -= 0.5
        raise Reprovado(f'corrigido e ainda fora do padrão: {texto(depois)} (estava em {texto(antes)})')
    finally:
        novo.unlink(missing_ok=True)


if __name__ == '__main__':
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_file():
        sys.exit(__doc__)
    try:
        sys.exit(main(sys.argv[1:]))
    except (Reprovado, subprocess.TimeoutExpired, ValueError, KeyError) as e:
        print(f'ERRO: áudio reprovado — {e}')
        sys.exit(3)
