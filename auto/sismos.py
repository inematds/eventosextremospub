#!/usr/bin/env python3
"""Dados oficiais USGS e vigia de alertas. Sem modelos nem APIs pagas."""
import argparse
from datetime import datetime, timedelta
import fcntl
from http.client import HTTPException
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


def obter(nome, esperas=(5, 20)):
    """Lista do USGS. Queda de rede ou resposta cortada tenta mais 2 vezes (22/12/2026); a última falha sobe."""
    req = Request(FEED + nome + '.geojson', headers={'User-Agent': 'INEMA-eventosextremospub/1.0'})
    for espera in (*esperas, None):
        try:
            with urlopen(req, timeout=40) as r:
                dados = json.load(r)
            if not isinstance(dados.get('features'), list):
                raise ValueError('USGS sem lista de eventos válida')
            return dados
        except (OSError, ValueError, HTTPException) as e:
            if espera is None:
                raise
            print(f'USGS falhou ({e}); tento de novo em {espera} s')
            time.sleep(espera)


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


# Pauta do diário (Nei, 09/12/2026): "analise se está repetindo fatos do terremoto; se não tem nenhuma informação
# nova relevante, ou seja, terremotos fracos, não publique no dia". Relevante = magnitude >= 6,0 ou PAGER amarelo+.
# (A flag tsunami do USGS sozinha não conta: vem marcada até em tremor 3,9 na Califórnia.)
# Na América do Sul (Brasil incluso) o corte é 5,0: perto do público já é notícia (Nei, 09/12/2026).
MAG_PAUTA = 6.0
MAG_PAUTA_SUL = 5.0


def na_america_do_sul(evento):
    c = (evento.get('geometry') or {}).get('coordinates') or []
    return len(c) >= 2 and -82 <= c[0] <= -34 and -56 <= c[1] <= 13


def relevante(evento):
    p = evento['properties']
    mag = p.get('mag') or 0
    return (mag >= MAG_PAUTA or (mag >= MAG_PAUTA_SUL and na_america_do_sul(evento))
            or p.get('alert') in ('yellow', 'orange', 'red'))


def ultima_publicada(ed_atual):
    """Edição de terremoto mais recente (diário ou alerta) que entrou na fila do x3, sem contar a atual."""
    for p in sorted((RAIZ / 'edicoes').glob('*-terremotos*'), reverse=True):
        if p.name != Path(ed_atual).name and p.is_dir() and enfileirado('clima/' + p.name):
            return p
    return None


def inicio_janela(ed):
    """Momento (epoch) da coleta da última edição publicada; eventos depois dele são novos."""
    f = ed / 'pesquisa/bruto/baixado_em.txt'
    if f.exists():
        return datetime.fromisoformat(f.read_text().strip()).timestamp()
    yt = ed / 'yt.txt'
    return yt.stat().st_mtime if yt.exists() else None


def pauta(bruto, desde, ja_cobertos=()):
    """Eventos relevantes ocorridos depois de `desde`, sem os já cobertos por alerta. Mais fortes primeiro."""
    eventos = {}
    for nome in ['all_day', '4.5_week', 'significant_month']:
        f = Path(bruto) / f'usgs_{nome}.geojson'
        if f.exists():
            for e in json.loads(f.read_text())['features']:
                eventos[e['id']] = e
    novos = [e for e in eventos.values()
             if e['properties']['time'] / 1000 > desde and e['id'] not in ja_cobertos and relevante(e)]
    return sorted(novos, key=lambda e: (e['properties'].get('mag') or 0), reverse=True)


def checar_pauta(ed):
    ed = Path(ed)
    ant = ultima_publicada(ed)
    desde = inicio_janela(ant) if ant else None
    if desde is None:
        desde = time.time() - 86400
    cobertos = set()
    for p in (RAIZ / 'edicoes').glob('*-terremotos-alerta-*/pesquisa/evento-alerta.json'):
        cobertos.add(json.loads(p.read_text())['id'])
    novos = pauta(ed / 'pesquisa/bruto', desde, cobertos)
    resumo = {
        'desde': datetime.fromtimestamp(desde, TZ).isoformat(),
        'edicao_anterior': ant.name if ant else None,
        'criterio': f'magnitude >= {MAG_PAUTA} (América do Sul >= {MAG_PAUTA_SUL}) ou PAGER amarelo/laranja/vermelho, depois da edição anterior',
        'eventos': [{'id': e['id'], 'mag': e['properties'].get('mag'), 'alert': e['properties'].get('alert'),
                     'lugar': e['properties'].get('place'),
                     'hora': datetime.fromtimestamp(e['properties']['time'] / 1000, TZ).isoformat()} for e in novos],
    }
    salvar(ed / 'pesquisa/pauta.json', resumo)
    return resumo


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
    g.add_argument('--pauta', type=Path, metavar='EDICAO', help='grava pesquisa/pauta.json; sai 3 se não há evento novo relevante')
    p.add_argument('--estado', default=str(RAIZ / 'auto/sismos-estado.json'))
    p.add_argument('--fixture')
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    if a.quando:
        print(quando())
    elif a.alerta_do_dia:
        print(terremoto_do_dia(a.alerta_do_dia, exceto=f'{a.alerta_do_dia}-terremotos') or '')
    elif a.pauta:
        r = checar_pauta(a.pauta)
        for e in r['eventos']:
            print(f"{e['mag']} {e['alert'] or '-'} {e['lugar']} {e['hora']}")
        if not r['eventos']:
            print(f"sem evento novo relevante desde {r['desde']} ({r['criterio']})")
            raise SystemExit(3)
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
