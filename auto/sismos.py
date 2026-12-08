#!/usr/bin/env python3
"""Dados oficiais USGS e vigia de alertas. Sem modelos nem APIs pagas."""
import argparse
from datetime import datetime, timedelta
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
TZ = ZoneInfo('America/Sao_Paulo')
FEED = 'https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/'


def quando(agora=None):
    agora = agora or datetime.now(TZ)
    # Usa o próximo horário regular do lives10, sempre a partir das 06h.
    for dias in (0, 1):
        base = agora + timedelta(days=dias)
        for hora in range(6, 22):
            slot = base.replace(hour=hora, minute=15, second=0, microsecond=0)
            if slot > agora:
                return slot.strftime('%Y-%m-%d %H:%M')


def nivel(evento):
    p = evento['properties']
    if p.get('tsunami'):
        # Flag USGS indica possibilidade, não confirma alerta vigente de tsunami.
        return 3
    if p.get('alert') in ('orange', 'red'):
        return 2
    return 1 if (p.get('mag') or 0) >= 6.5 else 0


def candidatos(dados, vistos, agora):
    saida = []
    for e in dados['features']:
        idade = agora - e['properties']['time'] / 1000
        n = nivel(e)
        if 0 <= idade <= 7200 and n > vistos.get(e['id'], 0):
            saida.append(e)
    return sorted(saida, key=lambda e: (nivel(e), e['properties']['time']), reverse=True)


def obter(nome):
    req = Request(FEED + nome + '.geojson', headers={'User-Agent': 'INEMA-eventosextremospub/1.0'})
    with urlopen(req, timeout=40) as r:
        dados = json.load(r)
    if not isinstance(dados.get('features'), list):
        raise ValueError('USGS sem lista de eventos válida')
    return dados


def salvar(pasta, dados):
    pasta.parent.mkdir(parents=True, exist_ok=True)
    tmp = pasta.with_suffix('.tmp')
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2))
    tmp.replace(pasta)


def enfileirado(origem):
    banco = RAIZ.parent / 'yt-pub-x3/data/x3.db'
    with sqlite3.connect(f'file:{banco}?mode=ro', uri=True) as con:
        return con.execute('SELECT id FROM itens WHERE canal=? AND origem=?', ('lives10', origem)).fetchone()


def terremoto_do_dia(dia, exceto=None):
    """Um Terremoto grande por dia (Nei, 08/12/2026). Devolve o nome da edição que já ocupa o dia.

    Conta o diário que já começou (a pasta existe) e qualquer alerta do dia que já entrou na fila do x3.
    `exceto` é a pasta do próprio alerta, para a retomada de uma tentativa que falhou."""
    for p in sorted((RAIZ / 'edicoes').glob(f'{dia}-terremotos*')):
        if exceto and p.name == Path(exceto).name:
            continue
        if p.name == f'{dia}-terremotos' or enfileirado('clima/' + p.name):
            return p.name
    return None


def vigiar(a):
    estado = Path(a.estado)
    estado.parent.mkdir(parents=True, exist_ok=True)
    with estado.with_suffix('.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('vigia já em execução')
            return
        dados = json.loads(Path(a.fixture).read_text()) if a.fixture else obter('all_day')
        anterior = json.loads(estado.read_text()) if estado.exists() else None
        if anterior is None:
            inicial = {'vistos': {e['id']: nivel(e) for e in dados['features']}, 'tentativas': {}, 'edicoes': {}}
            if not a.dry_run:
                salvar(estado, inicial)
            print('Vigia inicializado: eventos anteriores registrados, sem disparar alertas antigos.')
            return
        agora = time.time()
        for e in candidatos(dados, anterior['vistos'], agora):
            eid = e['id']
            if not re.fullmatch(r'[A-Za-z0-9_-]+', eid):
                continue
            if agora - anterior['tentativas'].get(eid, 0) < 1800:
                continue
            dia = datetime.now(TZ).strftime('%Y-%m-%d')
            ident = f'{eid}-n{nivel(e)}'
            chave = f'{eid}-n{nivel(e)}'
            ed = Path(anterior.get('edicoes', {}).get(chave, RAIZ / f'edicoes/{dia}-terremotos-alerta-{ident}'))
            print(f'Alerta: {eid}, magnitude {e["properties"].get("mag")}, nível {nivel(e)}', flush=True)
            ocupado = terremoto_do_dia(dia, exceto=ed)
            if ocupado:
                # Já tem o terremoto de hoje: registra o evento sem vídeo; o diário seguinte cobre os últimos dias.
                print(f'Sem vídeo: o terremoto de hoje já é {ocupado}', flush=True)
                if not a.dry_run:
                    anterior['vistos'][eid] = nivel(e)
                    salvar(estado, anterior)
                continue
            if a.dry_run:
                continue
            anterior.setdefault('edicoes', {})[chave] = str(ed)
            anterior['tentativas'][eid] = agora
            salvar(estado, anterior)
            if not enfileirado('clima/' + ed.name):
                ed.mkdir(parents=True, exist_ok=True)
                salvar(ed / 'pesquisa/evento-alerta.json', e)
                env = dict(os.environ, SISMO_ID=ident, ED=str(ed), FILA_ROTINA='1', REUSAR_ROTEIRO='1' if (ed / 'video.mp4').exists() else '0')
                subprocess.run(['bash', str(RAIZ / 'auto/rodar.sh'), dia, 'sismo-alerta'], env=env, timeout=42000, check=False)
            if enfileirado('clima/' + ed.name):
                anterior['vistos'][eid] = nivel(e)
                salvar(estado, anterior)
            # Um alerta por rodada; falha pode ser retomada com a mesma pasta e origem.
            break


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--quando', action='store_true')
    g.add_argument('--coletar', type=Path)
    g.add_argument('--vigiar', action='store_true')
    g.add_argument('--item', help='consulta local por origem, sem APIs')
    g.add_argument('--alerta-do-dia', metavar='AAAA-MM-DD', help='imprime o alerta do dia já na fila (o diário então não sai)')
    p.add_argument('--estado', default=str(RAIZ / 'auto/sismos-estado.json'))
    p.add_argument('--fixture')
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    if a.quando:
        print(quando())
    elif a.alerta_do_dia:
        print(terremoto_do_dia(a.alerta_do_dia, exceto=f'{a.alerta_do_dia}-terremotos') or '')
    elif a.item:
        item = enfileirado(a.item)
        print(item[0] if item else '')
    elif a.coletar:
        for nome in ['all_day', '4.5_week', 'significant_month']:
            salvar(a.coletar / f'usgs_{nome}.geojson', obter(nome))
        (a.coletar / 'baixado_em.txt').write_text(datetime.now(TZ).isoformat())
        print('USGS: 24h, semana e significativos do mês coletados')
    else:
        vigiar(a)


if __name__ == '__main__':
    main()
