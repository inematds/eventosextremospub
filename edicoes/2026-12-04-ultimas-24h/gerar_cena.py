#!/usr/bin/env python3
"""Gera a cena vertical de 04/12/2026. --canto usa os tempos do avatar."""
import csv, difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

AQUI = Path(__file__).resolve().parent
DATA = "04/12/2026"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())
B = AQUI / "pesquisa/bruto"


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda ou fala), mantendo os tempos."""
    tok, W = texto.split(), t["palavras"]
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [n(x) for x in tok], [n(p["w"]) for p in W], autojunk=False).get_opcodes():
        if op == "equal":
            out += [{"w": tok[i1 + k], "t": W[j1 + k]["t"], "f": W[j1 + k]["f"]} for k in range(i2 - i1)]
        elif i2 > i1:
            a = W[j1]["t"] if j2 > j1 else (W[j1 - 1]["f"] if j1 else t["ini"])
            b = W[j2 - 1]["f"] if j2 > j1 else (W[j1]["t"] if j1 < len(W) else a + .3)
            d = (b - a) / (i2 - i1)
            out += [{"w": tok[i1 + k], "t": round(a + k * d, 3), "f": round(a + (k + 1) * d, 3)} for k in range(i2 - i1)]
    return out


ROT = {f["id"]: f["legenda"] for f in json.loads((AQUI / "falas.json").read_text())}
assert [t["id"] for t in T] == list(ROT)
assert all(t["palavras"] for t in T)
for t in T:
    t["palavras"] = roteiro(t, ROT[t["id"]])
FALA = {t["id"]: t for t in T}


def em(fid, palavra, k=1):
    achou = 0
    for p in FALA[fid]["palavras"]:
        if n(palavra) == n(p["w"]):
            achou += 1
            if achou == k:
                return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in FALA[fid]["palavras"]))


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.6, 2)
DIA = '2026-12-04'
DIAS = ['seg', 'ter', 'qua', 'qui', 'sex', 'sáb', 'dom']
AZUL = '#5ec8ff'
LARANJA = '#fb923c'
AMARELO = '#facc15'
VERMELHO = '#ff2a1f'
R = json.loads((B / 'resumo.json').read_text())
CORTE = datetime.fromisoformat(R['janela_utc'][1])
BRT = timezone(timedelta(hours=-3))
assert CORTE.astimezone(BRT).date().isoformat() == DIA


def b_rt(utc):
    return utc.astimezone(BRT).strftime('%d/%m · %Hh%M')


sensores = {}
soma = {}
for x in json.loads((B / 'cemaden_getJson2_todas_ufs.json').read_text()):
    try:
        t = datetime.strptime(x['datahoraUltimovalor'], '%d/%m/%y %H:%M').replace(tzinfo=timezone.utc)
        valor = float(x['acc24hr'])
    except (KeyError, ValueError, TypeError):
        continue
    if x['tipoestacao'] == 1 and CORTE - timedelta(hours=6) < t <= CORTE and valor >= 0:
        assert x['idestacao'] not in sensores
        sensores[x['idestacao']] = (x, t, valor)
        soma[x['uf']] = soma.get(x['uf'], 0) + valor

brasil = round(sum(soma.values()), 2)
ranking = sorted(soma.items(), key=lambda x: -x[1])[:3]
assert (brasil, len(sensores)) == (11393.80, 1306)
assert [(uf, round(v, 2)) for uf, v in ranking] == [('MG', 3452.32), ('RJ', 2043.53), ('RO', 1008.38)]
locais = {
    'f2': ('Itapuã do Oeste', -63.16, -9.20, 18258, 154.8, '154,8'),
    'f3': ('Jampruca', -41.81, -18.46, 17274, 91.4, '91,4'),
}
for cidade, _, _, sensor, valor, _ in locais.values():
    x, _, v = sensores[sensor]
    assert cidade.upper() == x['cidade'] and v == valor

metar = json.loads((B / 'noaa_metar_brasil_24h.json').read_text())
porto, = [o for o in metar if o['icaoId'] == 'SBPA' and o['reportTime'] == DIA + 'T08:00:00.000Z']
assert porto['temp'] == 13

avisos = json.loads((B / 'inmet_avisos_ativos.json').read_text())
corte_local = CORTE.astimezone(BRT).strftime('%Y-%m-%d %H:%M')
amanha = (CORTE.astimezone(BRT).date() + timedelta(days=1)).isoformat()


def aviso(grupo, severidade, valido):
    item, = [a for a in avisos[grupo] if a['descricao'] == 'Tempestade'
             and a['severidade'] == severidade and not a['encerrado'] and valido(a)]
    return item


amarelo = aviso('hoje', 'Perigo Potencial', lambda a: a['inicio'] <= corte_local < a['fim'])
laranja = aviso('hoje', 'Perigo', lambda a: a['inicio'] <= corte_local < a['fim'])
aviso_amanha = aviso('futuro', 'Perigo Potencial', lambda a: a['inicio'].startswith(amanha))


def municipios(item):
    return len(set(filter(None, item['geocodes'].split(','))))


assert [(a['id'], municipios(a)) for a in (amarelo, laranja, aviso_amanha)] == [
    (56586, 2619), (56585, 122), (56588, 3104),
]
assert set(laranja['estados'].split(',')) == {'Acre', 'Amazonas', 'Rondônia', 'Mato Grosso'}
assert '60-100 km/h' in laranja['riscos'][0] and 'granizo' in laranja['riscos'][0]

focos = {}
ref = ceara = para = 0
with (B / 'inpe_focos_diario_br_20261203.csv').open() as f:
    for linha in csv.DictReader(f):
        assert linha['data_hora_gmt'].startswith('2026-12-03')
        if linha['satelite'] != 'AQUA_M-T':
            continue
        ref += 1
        ceara += linha['estado'] == 'CEARÁ'
        para += linha['estado'] == 'PARÁ'
        lat, lon = float(linha['lat']), float(linha['lon'])
        focos.setdefault(linha['estado'], {}).setdefault((round(lat / .05), round(lon / .05)), [lon, lat])
assert (ref, ceara, para) == (645, 79, 430)

p7 = json.loads((B / 'previsao7d.json').read_text())
d0 = datetime.fromisoformat(DIA)
assert p7['dias'] == [(d0 + timedelta(days=i)).date().isoformat() for i in range(7)]
rotulos = [DIAS[datetime.fromisoformat(d).weekday()] for d in p7['dias']]
dias = p7['por_dia']
regioes = p7['soma_7d_por_regiao_mm']
total7 = p7['soma_7d_mm']
reg_cores = [('N', '#2dd4bf'), ('NE', AMARELO), ('CO', LARANJA), ('SE', '#f472b6'), ('S', AZUL)]
series = [{'nome': r, 'cor': c, 'v': [d['por_regiao_mm'][r] for d in dias]} for r, c in reg_cores]
assert [d['dia'] for d in dias] == p7['dias']
for i, d in enumerate(dias):
    assert abs(sum(s['v'][i] for s in series) - d['soma_chuva_mm']) < .2
for s in series:
    assert abs(sum(s['v']) - regioes[s['nome']]) < .2
assert total7 == 978.3
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2026-12-06', 221.5)
assert max(regioes, key=regioes.get) == 'N' and regioes['N'] == 325.5
assert max(d['tmax_pico'] for d in dias) == [40.2, 'Teresina']

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
assert len(capitais) == 27
for i, dia in enumerate(dias):
    assert abs(sum(c['daily']['precipitation_sum'][i] for c in capitais) - dia['soma_chuva_mm']) < .2
rio_branco = capitais[1]
assert -10 < rio_branco['latitude'] < -9.9 and -68 < rio_branco['longitude'] < -67
assert rio_branco['daily']['time'][1] == amanha and rio_branco['daily']['precipitation_sum'][1] == 19.8

cuiaba = capitais[24]
assert -16 < cuiaba['latitude'] < -15 and -57 < cuiaba['longitude'] < -56
assert cuiaba['daily']['time'][0] == DIA and cuiaba['daily']['precipitation_sum'][0] == 22.2

br = (-53.5, -13.5, 3.18)
paranhos = (-55.43, -23.89)
salgado = (porto['lon'], porto['lat'])
acre = (-67.81, -9.97)
oeste = (-63.4, -10.0, 4.12)
muda_brasil = em('f6', 'Brasil') - .12
muda_amarelo = em('f7', 'Amarelo') - .18
muda_acre = em('f8', 'Em') - .12
vistas = {
    'f1': br, 'f4': (*paranhos, 4.12), 'f5': (*salgado, 4.12),
    'f6': (-39.5, -5.35, 4.15), 'f7': oeste,
    'f8': br, 'f9': br, 'f10': br, 'f11': br, 'f12': br,
}
for fid, (_, lon, lat, *_) in locais.items():
    vistas[fid] = (lon, lat, 4.42)
mudancas = {
    'f6': (muda_brasil, br),
    'f7': (muda_amarelo, br),
    'f8': (muda_acre, (*acre, 4.42)),
}


def vista(t, v, pitch=0):
    lon, lat, zoom = v
    return {'t': t, 'lon': lon, 'lat': lat, 'zoom': zoom, 'pitch': pitch}


camera = [vista(0, vistas['f1'])]
for t in T:
    fid, a, b = t['id'], t['ini'], t['fim']
    v = vistas[fid]
    if fid != 'f1':
        camera.append(vista(a + min(.28, (b-a)/6), v, 5))
    if fid in mudancas:
        troca, proxima = mudancas[fid]
        assert a < troca < b, fid
        camera.append(vista(a + (troca-a)*.75, v, 5))
        v = proxima
        camera.append(vista(troca + min(.45, (b-troca)*.4), v, 5))
    lon, lat, zoom = v
    camera.append(vista(b - min(.18, (b-a)/6), (lon, lat, zoom+.06), 6))
assert all(a['t'] < b['t'] for a, b in zip(camera, camera[1:]))

horas = json.loads((AQUI / 'sat/web/ir_tempos.json').read_text())
assert len(horas) == 48
assert horas[0] == '2026-12-03T08:00:00Z' and horas[-1] == '2026-12-04T08:00:00Z'
assert horas == sorted(set(horas))


def suavizar(src, infravermelho=False):
    """Mistura a borda do recorte regional com o fundo do mapa."""
    caminho = AQUI / src
    sufixo = '-nuvens.png' if infravermelho else '-mescla.png'
    destino = caminho.with_name(caminho.stem + sufixo)
    if not destino.is_file() or destino.stat().st_mtime < caminho.stat().st_mtime:
        with Image.open(caminho) as original:
            img = original.convert('RGBA')
        w, h = img.size
        margem = 380 if infravermelho else 320
        horizontal = Image.new('L', (w, 1))
        vertical = Image.new('L', (1, h))
        for eixo, tamanho in [(horizontal, w), (vertical, h)]:
            rampa = [min(1, min(i, tamanho - 1 - i) / margem) for i in range(tamanho)]
            eixo.putdata([round(255 * u * u * (3 - 2 * u)) for u in rampa])
        alfa = ImageChops.multiply(horizontal.resize((w, h)), vertical.resize((w, h)))
        if infravermelho:
            r, g, b, _ = img.split()
            canal_max = ImageChops.lighter(ImageChops.lighter(r, g), b)
            canal_min = ImageChops.darker(ImageChops.darker(r, g), b)
            saturacao = ImageChops.subtract(canal_max, canal_min)
            # Mantém visíveis os realces coloridos do IR e deixa o mapa aparecer sob os tons cinza.
            alfa = ImageChops.multiply(alfa, saturacao.point(
                [round(75 + 180 * min(1, i / 90)) for i in range(256)]))
        img.putalpha(alfa)
        img.save(destino, compress_level=1)
    return destino.relative_to(AQUI).as_posix()


indices_ir = range(len(horas))
quadros = [suavizar(f'sat/web/ir{i:02d}.jpg', infravermelho=True) for i in indices_ir]
assert (AQUI / 'sat/web/mundo.jpg').is_file()
sat = {
    'fundo': {'src': 'sat/web/mundo.jpg', 'bbox': [-180, -60, 180, 75], 'tint': [170, 170, 175]},
    'base': suavizar('sat/web/geocolor.jpg'), 'bbox': [-76, -35, -33, 7], 'tint': [170, 170, 175],
    'ir': {'frames': quadros, 'tempos': [b_rt(datetime.fromisoformat(horas[i])) for i in indices_ir],
           'ini': 0, 'fim': ini('f2'), 'dur': max(.5, ini('f2')-.3), 'alfa': .89, 'rotulo': 'GOES-19 · IR · 03/12 05h–04/12 05h BRT'},
}


def seguinte(fid):
    return ini(f'f{int(fid[1:])+1}')


def estado(id_, ufs, a, b, cor, alfa=.28):
    return {'id': id_, 'ufs': ufs, 'ini': a, 'fim': b, 'cor': cor, 'alfa': alfa}


def pin(nome, sub, lon, lat, a, b):
    return {'nome': nome, 'sub': sub, 'lon': lon, 'lat': lat, 'ini': a, 'fim': b, 'h': 46}


def contagem(valor, unid, fim_anim, inicio_painel, cor=AZUL, dec=0):
    inicio = max(inicio_painel, fim_anim - 1)
    return {'de': 0, 'ate': valor, 'unid': unid, 'ini': inicio, 'dur': max(.1, fim_anim-inicio),
            'cor': cor, 'dec': dec}


a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12 = (ini(f'f{i}') for i in range(2, 13))
estados = [
    estado('abertura-ro', ['RO'], -.7, a2, [60, 150, 255], .33),
    estado('abertura-pi', ['PI'], -.7, a2, [255, 42, 31], .23),
    estado('mato-grosso-do-sul', ['MS'], a4, a5, [251, 146, 60]),
    estado('rio-grande-do-sul', ['RS'], a5, a6, [60, 150, 255]),
    estado('ceara', ['CE'], a6, muda_brasil, [255, 140, 26], .34),
    estado('norte-previsto', ['AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO'],
           em('f9', 'Norte'), a10, [45, 212, 191], .32),
    estado('maiores-somas', [uf for uf, _ in ranking], a10, a11, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60)}
for a, inicio, fim_aviso in [(laranja, a7, muda_amarelo), (amarelo, muda_amarelo, a8),
                            (aviso_amanha, a8, muda_acre)]:
    geo = json.loads(a['poligono'])
    assert geo['type'] in {'Polygon', 'MultiPolygon'}
    polys = [geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates']
    coords = [p for rings in polys for p in rings[0]]
    x0, y0 = min(p[0] for p in coords), min(p[1] for p in coords)
    x1, y1 = max(p[0] for p in coords), max(p[1] for p in coords)
    w = h = 1024
    mask = Image.new('L', (w, h))
    draw = ImageDraw.Draw(mask)
    for rings in polys:
        for i, ring in enumerate(rings):
            px = [((x-x0)/(x1-x0)*(w-1), (y1-y)/(y1-y0)*(h-1)) for x, y in ring]
            draw.polygon(px, fill=155 if i == 0 else 0)
    img = Image.new('RGB', (w, h), cores_aviso[a['severidade']])
    img.putalpha(mask)
    src = f"sat/web/aviso-{a['id']}.png"
    img.save(AQUI / src)
    imagens.append({'src': src, 'bbox': [x0, y0, x1, y1], 'ini': inicio,
                    'fim': fim_aviso, 'alfa': .8})

pinos = [
    pin('Paranhos (MS)', 'Áreas rurais do município', *paranhos, a4+.55, a5-.12),
    pin('Porto Alegre (RS)', 'Aeroporto Salgado Filho', *salgado, a5+.55, a6-.12),
    pin('Rio Branco (AC)', 'Previsão para sábado', *acre, muda_acre+.55, a9-.12),
]
paineis = []
fontes = [
    {'ini': 0, 'fim': a2, 'html': '<b>CEMADEN · Open-Meteo</b> | NASA GIBS / GOES-19'},
]
for fid, (cidade, lon, lat, sensor, valor, palavra) in locais.items():
    x, t, _ = sensores[sensor]
    a, b = ini(fid), seguinte(fid)
    estados.append(estado(fid, [x['uf']], a, b, [60, 150, 255]))
    pinos.append(pin(f'{cidade} ({x["uf"]})', 'Pluviômetro CEMADEN', lon, lat, a+.55, b-.12))
    paineis.append({'ini': a, 'fim': b, 'k': f'CHUVA MEDIDA · {cidade}',
                    'contador': contagem(valor, 'MM EM 24 H', em(fid, palavra), a, dec=1),
                    'l': x['nomeestacao']})
    fontes.append({'ini': a, 'fim': b, 'html': f'<b>CEMADEN</b> · sensor {sensor} · {b_rt(t)} BRT'})

pontos = [
    {'id': uf, 'ini': a6 if uf == 'CEARÁ' else muda_brasil, 'fim': a7,
     'dados': [{'p': p, 'i': i} for i, p in enumerate(pts.values())],
     'dur': 1.5, 'raio': 3, 'cor': [255, 100, 26]}
    for uf, pts in focos.items()
]
hero = [{
    'ini': 0, 'fim': a2-.05,
    'html': f'<div class="t1" style="font-size:116px;margin-bottom:18px">{DATA}</div>'
            '<div class="t3" style="font-size:122px;margin-top:0">154,8 MM</div>'
            '<div class="t4">CHUVA EM ITAPUÃ DO OESTE (RO)</div>'
            '<div class="t4" style="margin-top:18px;color:#ff8a80">Teresina pode chegar a 40,2 °C</div>',
}]
paineis += [
    {'ini': a4, 'fim': a5, 'k': 'EMERGÊNCIA · PARANHOS (MS)',
     'contador': contagem(90, 'DIAS', em('f4', '90'), a4, LARANJA),
     'l': 'Chuvas intensas em novembro'},
    {'ini': a5, 'fim': a6, 'k': 'TEMPERATURA MEDIDA · PORTO ALEGRE',
     'contador': contagem(porto['temp'], '°C', em('f5', '13'), a5),
     'l': 'Aeroporto Salgado Filho · 05h BRT'},
    {'ini': a6, 'fim': muda_brasil, 'k': 'FOCOS DE CALOR · CEARÁ',
     'contador': contagem(ceara, 'FOCOS', em('f6', '79'), a6, LARANJA),
     'l': '03/12 UTC · satélite de referência'},
    {'ini': muda_brasil, 'fim': a7, 'k': 'FOCOS DE CALOR · BRASIL',
     'contador': contagem(ref, 'FOCOS', em('f6', '645'), muda_brasil, LARANJA),
     'l': '03/12 UTC · Pará: 430 focos'},
    {'ini': a7, 'fim': muda_amarelo, 'k': 'SEXTA · AVISO LARANJA',
     'contador': contagem(municipios(laranja), 'MUNICÍPIOS', em('f7', 'laranja'), a7, LARANJA),
     'l': 'Áreas de AC, AM, RO e MT · até 09h'},
    {'ini': muda_amarelo, 'fim': a8, 'k': 'SEXTA · AVISO AMARELO',
     'contador': contagem(municipios(amarelo), 'MUNICÍPIOS', em('f7', 'chuva'), muda_amarelo, AMARELO),
     'l': 'Até 23h59 · Cuiabá: 22,2 mm previstos'},
    {'ini': a8, 'fim': muda_acre, 'k': 'SÁBADO · AVISO AMARELO',
     'contador': contagem(municipios(aviso_amanha), 'MUNICÍPIOS', em('f8', 'amarelo'), a8, AMARELO),
     'l': 'INMET · perigo potencial de tempestade'},
    {'ini': muda_acre, 'fim': a9, 'k': 'SÁBADO · RIO BRANCO (AC)',
     'contador': contagem(19.8, 'MM PREVISTOS', em('f8', '19,8'), muda_acre, dec=1),
     'l': 'Open-Meteo · ponto da capital'},
    {'ini': a9, 'fim': a10, 'k': 'CHUVA PREVISTA · 7 DIAS' if CANTO else 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(int(total7), 'MM SOMADOS', em('f9', 'dias'), a9),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a9+.2, 'dur': 1.6,
                 'linha': {'nome': 'Máx. média (°C)<style>.graf circle+text{display:none}</style>',
                           'cor': VERMELHO, 'v': [d['tmax_media'] for d in dias]}},
     'itens': [] if CANTO else [
         {'t': em('f9', 'domingo'), 'txt': 'Dom 06/12: 221,5 mm somados'},
         {'t': em('f9', 'Norte'), 'txt': 'Norte: 325,5 mm somados'},
         {'t': em('f9', 'Teresina'), 'txt': 'Teresina: até 40,2 °C'},
     ],
     'l': 'Open-Meteo · chuva somada nas capitais'},
    {'ini': a10, 'fim': a11, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(int(brasil), 'MM·ESTAÇÃO', em('f10', '11.393'), a10),
     'ranking': {'itens': [{'nome': uf, 'v': int(v)} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a10+.3, 'dur': 1.0},
     'itens': [{'t': em('f10', '978'), 'txt': '7 dias nas capitais: 978 mm previstos'}],
     'l': 'CEMADEN · 1.306 pluviômetros<style>.painel .rk .r .nm{flex:0 0 18%}'
          'body.cn .painel .n{font-size:80px}body.cn .painel .u{font-size:24px}</style>'},
    {'ini': a11, 'fim': a12, 'k': 'COMENTA AQUI',
     'itens': [{'t': em('f11', 'região'), 'txt': 'Sua região?'}, {'t': em('f11', 'cidade'), 'txt': 'Sua cidade?'}]},
]
for p in paineis:
    c = p.get('contador')
    if c:
        assert p['ini'] <= c['ini'] < c['ini'] + c['dur'] < p['fim'], p['k']

fontes += [
    {'ini': a4, 'fim': a5, 'html': '<b>Diário Oficial de MS</b> · publicação de 03/12'},
    {'ini': a5, 'fim': a6, 'html': '<b>NOAA / METAR SBPA</b> · 04/12 às 05h BRT'},
    {'ini': a6, 'fim': a7, 'html': '<b>INPE Queimadas</b> · AQUA_M-T · 03/12 UTC'},
    {'ini': a7, 'fim': muda_amarelo, 'html': '<b>INMET 56585</b> · vigente no corte, 05h30 BRT'},
    {'ini': muda_amarelo, 'fim': a8, 'html': '<b>INMET 56586</b> · sexta, 04/12 | <b>Open-Meteo</b> · Cuiabá'},
    {'ini': a8, 'fim': muda_acre, 'html': '<b>INMET 56588</b> · sábado, 05/12 · até 23h59'},
    {'ini': muda_acre, 'fim': a9, 'html': '<b>Open-Meteo</b> · sábado, 05/12 · Rio Branco'},
    {'ini': a9, 'fim': a10, 'html': '<b>Open-Meteo</b> · 04–10/12 · chuva somada em 27 capitais'
                                     + (' · Dom: 221,5 mm · N: 325,5 mm · Teresina: até 40,2 °C' if CANTO else '')},
    {'ini': a10, 'fim': a11, 'html': '<b>CEMADEN</b> · mm·estação por UF | <b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a11, 'fim': a12, 'html': f'CLIMA 24 H · {DATA}'},
]
cta = {'ini': a12, 'fim': DUR + .3, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
ids_inmet = ', '.join(str(a['id']) for a in (laranja, amarelo, aviso_amanha))

cores = {**dict.fromkeys(('chuva', 'milimetros', 'pluviometro', 'pluviometros', 'somados'), AZUL),
         **dict.fromkeys(('laranja', 'alerta', 'focos', 'emergencia', 'tempestade'), LARANJA),
         **dict.fromkeys(('graus',), VERMELHO),
         **dict.fromkeys(('amarelo', 'comenta', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'rondonia', 'itapua', 'oeste', 'jampruca', 'minas', 'paranhos', 'alegre',
           'ceara', 'brasil', 'cuiaba', 'teresina', 'norte', 'branco'}
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t['palavras']):
        w = p['w']
        k = n(w)
        if bloco and sum(len(x['w']) + 1 for x in bloco) + len(w) > 19:
            legenda.append({'ini': bloco[0]['t']-.05, 'fim': p['t']+.12, 'palavras': bloco})
            bloco = []
        cor = cores.get(k) or (AMARELO if k in lugares else None) or (AZUL if re.search(r'\d', k) else None)
        bloco.append({'w': w, 't': p['t'], **({'cor': cor} if cor else {})})
        if len(bloco) == 3 or w[-1:] in '.?!,:' or i == len(t['palavras'])-1:
            legenda.append({'ini': bloco[0]['t']-.05, 'fim': p['f']+.12, 'palavras': bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    if b['ini'] - a['fim'] < .55:
        a['fim'] = b['ini']

C = {
    'layout': 'canto' if CANTO else 'avatar' if AVATAR else 'cheio',
    'padding_topo': 520, 'padding_baixo': 640 if CANTO else 820, 'duracao': DUR,
    'marca': 'INEMA · CLIMA 24 H', 'selo': 'CEMADEN · INMET · ' + DATA[:5],
    'camera': camera, 'sat': sat, 'estados': estados, 'imagens': imagens, 'pontos': pontos, 'pinos': pinos,
    'hero': hero, 'paineis': sorted(paineis, key=lambda p: p['ini']), 'cta': cta, 'fontes': sorted(fontes, key=lambda f: f['ini']), 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';')
print(f'cena.js · {DUR} s · {len(legenda)} blocos · IR {len(quadros)} quadros · '
      f'INMET {ids_inmet} · INPE {ref} · previsão {total7} mm')
