#!/usr/bin/env python3
"""Gera a cena vertical de 29/11/2026. --canto usa os tempos do avatar."""
import csv, difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

AQUI = Path(__file__).resolve().parent
DATA = "29/11/2026"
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
DIA = '2026-11-29'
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
assert (brasil, len(sensores)) == (14751.45, 1324)
assert [(uf, round(v, 2)) for uf, v in ranking] == [('SP', 5515.94), ('MG', 4014.73), ('RJ', 2366.67)]
locais = {
    'f2': ('Campestre', -46.25, -21.71, 19298, 111.8, '111,8'),
    'f3': ('Rochedo', -54.89, -19.95, 7926, 88.8, '88,8'),
}
for cidade, _, _, sensor, valor, _ in locais.values():
    x, _, v = sensores[sensor]
    assert cidade.upper() == x['cidade'] and v == valor

avisos = json.loads((B / 'inmet_avisos_ativos.json').read_text())
corte_local = CORTE.astimezone(BRT).strftime('%Y-%m-%d %H:%M')
hoje = {a['descricao']: a for a in avisos['hoje'] if a['inicio'] <= corte_local <= a['fim']}
assert set(hoje) == {'Acumulado de Chuva', 'Chuvas Intensas', 'Baixa Umidade'}
laranja = hoje['Acumulado de Chuva']
intensa = hoje['Chuvas Intensas']
seco = hoje['Baixa Umidade']
tempestade, = [a for a in avisos['futuro'] if a['descricao'] == 'Tempestade'
              and a['inicio'].startswith('2026-11-30')]


def municipios(aviso):
    return len(set(filter(None, aviso['geocodes'].split(','))))


for a, id_, sev, cidades in [(laranja, 56526, 'Perigo', 499),
                             (intensa, 56532, 'Perigo Potencial', 1347),
                             (seco, 56533, 'Perigo Potencial', 589),
                             (tempestade, 56527, 'Perigo Potencial', 1555)]:
    assert (a['id'], a['severidade'], municipios(a)) == (id_, sev, cidades)

focos = {}
ref = para = 0
with (B / 'inpe_focos_diario_br_20261128.csv').open() as f:
    for linha in csv.DictReader(f):
        assert linha['data_hora_gmt'].startswith('2026-11-28')
        if linha['satelite'] != 'AQUA_M-T':
            continue
        ref += 1
        if linha['estado'] == 'PARÁ':
            para += 1
        lat, lon = float(linha['lat']), float(linha['lon'])
        focos.setdefault(linha['estado'], {}).setdefault((round(lat / .05), round(lon / .05)), [lon, lat])
assert (ref, para) == (677, 359)
assert R['noaa_metar']['tmax_top'][0][:2] == [38, 'SBTE']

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
assert total7 == 892.2
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2026-12-05', 175.0)
assert max(regioes, key=regioes.get) == 'N' and regioes['N'] == 334.4
assert max(d['tmax_pico'] for d in dias) == [39.6, 'Teresina']

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
porto_velho, rio = capitais[0], capitais[18]
assert -9 < porto_velho['latitude'] < -8 and -23.1 < rio['latitude'] < -22.8
assert rio['daily']['time'][0] == p7['dias'][0] and rio['daily']['precipitation_sum'][0] == 16.7
assert porto_velho['daily']['time'][1] == p7['dias'][1] and porto_velho['daily']['precipitation_sum'][1] == 14.2

br = (-53, -13, 4.10)
brasil_focos = em('f4', 'Brasil')
vistas = {
    'f1': (-48.5, -17, 4.76),
    'f4': (-51.8, -4.7, 5.15),
    'f5': (-42.82, -5.06, 5.85),
    'f6': (-56.55, -29.25, 5.75),
    'f7': (-46.5, -20.8, 4.95),
    'f8': (-54.8, -12.6, 4.35),
    'f9': br, 'f10': br, 'f11': br, 'f12': br,
}
for fid, (_, lon, lat, *_) in locais.items():
    vistas[fid] = (lon, lat, 5.9)


def vista(t, v, pitch=0):
    lon, lat, zoom = v
    return {'t': t, 'lon': lon, 'lat': lat, 'zoom': zoom, 'pitch': pitch}


camera = [vista(0, vistas['f1'])]
for t in T:
    fid, a, b = t['id'], t['ini'], t['fim']
    v = vistas[fid]
    if fid != 'f1':
        camera.append(vista(a + min(.4, (b-a)/6), v, 5))
    if fid == 'f4':
        antes = min(.35, (brasil_focos-a)/3)
        depois = min(.65, (b-brasil_focos)/3)
        camera.append(vista(brasil_focos - antes, v, 5))
        v = br
        camera.append(vista(brasil_focos + depois, v, 5))
    lon, lat, zoom = v
    camera.append(vista(b - min(.24, (b-a)/5), (lon, lat, zoom+.07), 6))
assert all(a['t'] < b['t'] for a, b in zip(camera, camera[1:]))

horas = json.loads((AQUI / 'sat/web/ir_tempos.json').read_text())
assert len(horas) == 49 and horas[0] == '2026-11-28T08:00:00Z' and horas[-1] == '2026-11-29T08:00:00Z'


def suavizar(src):
    """Mistura a borda do recorte regional com o fundo do mapa."""
    caminho = AQUI / src
    destino = caminho.with_name(caminho.stem + '-borda.png')
    if not destino.is_file() or destino.stat().st_mtime < caminho.stat().st_mtime:
        with Image.open(caminho) as original:
            img = original.convert('RGBA')
        w, h = img.size
        margem = 150
        horizontal = Image.new('L', (w, 1))
        vertical = Image.new('L', (1, h))
        for eixo, tamanho in [(horizontal, w), (vertical, h)]:
            rampa = [min(1, min(i, tamanho - 1 - i) / margem) for i in range(tamanho)]
            eixo.putdata([round(255 * u * u * (3 - 2 * u)) for u in rampa])
        img.putalpha(ImageChops.multiply(horizontal.resize((w, h)), vertical.resize((w, h))))
        img.save(destino, compress_level=1)
    return destino.relative_to(AQUI).as_posix()


quadros = [suavizar(f'sat/web/ir{i:02d}.jpg') for i in range(len(horas))]
assert (AQUI / 'sat/web/mundo.jpg').is_file()
sat = {
    'fundo': {'src': 'sat/web/mundo.jpg', 'bbox': [-180, -60, 180, 75], 'tint': [170, 170, 175]},
    'base': suavizar('sat/web/geocolor.jpg'), 'bbox': [-76, -35, -33, 7], 'tint': [170, 170, 175],
    'ir': {'frames': quadros, 'tempos': [b_rt(datetime.fromisoformat(h)) for h in horas],
           'ini': 0, 'fim': ini('f2'), 'dur': max(.5, ini('f2')-.3), 'alfa': .89, 'rotulo': 'GOES-19 · IR · 28–29/11'},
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


a4, a5, a6, a7, a8, a9, a10, a11, a12 = (ini(f'f{i}') for i in range(4, 13))
estados = [
    estado('abertura', ['MG', 'SP', 'RJ'], -.7, ini('f2'), [251, 146, 60], .29),
    estado('pa', ['PA'], a4, a5, [255, 140, 26]),
    estado('pi', ['PI'], a5, a6, [255, 72, 51]),
    estado('rs', ['RS'], a6, a7, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60)}
for a, inicio, fim_aviso in [(intensa, a7, a8), (seco, a7, a8), (laranja, a7, a8),
                            (tempestade, a8, a9)]:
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
    pin('Teresina (PI)', 'Aeroporto · SBTE', -42.82, -5.06, a5+.38, a6),
    pin('São Borja (RS)', 'Acima da cota crítica', -56.00, -28.66, a6+1.0, em('f6', 'Uruguaiana')-.35),
    pin('Uruguaiana (RS)', 'Acima da cota crítica', -57.09, -29.76, em('f6', 'Uruguaiana')-.35, a7),
]
paineis = []
fontes = [{
    'ini': 0, 'fim': ini('f2'),
    'html': '<b>CEMADEN · INMET</b> | Satélite: NASA GIBS / GOES-19',
}]
for fid, (cidade, lon, lat, sensor, valor, palavra) in locais.items():
    x, t, _ = sensores[sensor]
    a, b = ini(fid), seguinte(fid)
    estados.append(estado(fid, [x['uf']], a, b, [60, 150, 255]))
    pinos.append(pin(f'{cidade} ({x["uf"]})', 'Pluviômetro CEMADEN', lon, lat, a+.35, b))
    paineis.append({'ini': a, 'fim': b, 'k': f'CHUVA MEDIDA · {cidade}',
                    'contador': contagem(valor, 'MM EM 24 H', em(fid, palavra), a, dec=1),
                    'l': x['nomeestacao']})
    fontes.append({'ini': a, 'fim': b, 'html': f'<b>CEMADEN</b> · sensor {sensor} · {b_rt(t)} BRT'})

pontos = [
    {'id': uf, 'ini': a4 if uf == 'PARÁ' else brasil_focos, 'fim': a5,
     'dados': [{'p': p, 'i': i} for i, p in enumerate(pts.values())],
     'dur': 1.5, 'raio': 3, 'cor': [255, 100, 26]}
    for uf, pts in focos.items()
]
hero = [{
    'ini': 0, 'fim': ini('f2')-.05,
    'html': f'<div class="t1" style="font-size:118px;margin-bottom:18px">{DATA}</div>'
            '<div class="t3" style="margin-top:0">111,8 MM</div>'
            '<div class="t4">CHUVA EM CAMPESTRE (MG)</div>'
            '<div class="t4" style="margin-top:18px">Cheia no rio Uruguai<br>Aviso laranja no Sudeste</div>',
}]
paineis += [
    {'ini': a4, 'fim': brasil_focos, 'k': 'FOCOS DE CALOR · PARÁ',
     'contador': contagem(para, 'FOCOS', em('f4', '359'), a4, LARANJA),
     'l': 'INPE · AQUA_M-T · 28/11 UTC'},
    {'ini': brasil_focos, 'fim': a5, 'k': 'FOCOS DE CALOR · BRASIL',
     'contador': contagem(ref, 'FOCOS', em('f4', '677'), brasil_focos, LARANJA),
     'l': 'INPE · AQUA_M-T · 28/11 UTC'},
    {'ini': a5, 'fim': a6, 'k': 'TEMPERATURA MEDIDA · TERESINA',
     'contador': contagem(38, '°C', em('f5', '38'), a5, VERMELHO),
     'l': 'Aeroporto · sábado às 16h BRT'},
    {'ini': a6, 'fim': a7, 'k': 'CHEIA DO RIO URUGUAI',
     'contador': contagem(2, 'CIDADES', em('f6', '2'), a6),
     'l': 'Acima da cota crítica · boletim de sábado'},
    {'ini': a7, 'fim': a8, 'k': 'DOMINGO · AVISO LARANJA',
     'contador': contagem(municipios(laranja), 'MUNICÍPIOS', em('f7', '499'), a7, LARANJA),
     'l': 'SP, MG e RJ · risco de alagamento<br>Rio de Janeiro: 16,7 mm previstos'},
    {'ini': a8, 'fim': a9, 'k': 'SEGUNDA · AVISO AMARELO',
     'contador': contagem(municipios(tempestade), 'MUNICÍPIOS', em('f8', '1.555'), a8, AMARELO),
     'l': 'Risco de tempestade · 30/11<br>Porto Velho: 14,2 mm previstos'},
    {'ini': a9, 'fim': a10, 'k': 'CHUVA PREVISTA · 7 DIAS' if CANTO else 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(int(total7), 'MM SOMADOS', em('f9', 'dias'), a9),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [6], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a9+.2, 'dur': 1.6,
                 'linha': {'nome': 'Máx. média (°C)<style>.graf circle+text{display:none}</style>',
                           'cor': VERMELHO, 'v': [d['tmax_media'] for d in dias]}},
     'itens': [] if CANTO else [
         {'t': em('f9', 'sábado'), 'txt': 'Sáb 05/12: 175 mm'},
         {'t': em('f9', 'Norte'), 'txt': 'Norte: 334,4 mm'},
         {'t': em('f9', 'Teresina'), 'txt': 'Teresina: até 39,6 °C'},
     ],
     'l': 'Open-Meteo · soma nas capitais'},
    {'ini': a10, 'fim': a11, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(int(brasil), 'MM·ESTAÇÃO', em('f10', '14.751'), a10),
     'ranking': {'itens': [{'nome': uf, 'v': int(v)} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a10+.3, 'dur': 1.0},
     'itens': [{'t': em('f10', '892'), 'txt': 'Capitais: 892 mm previstos' if CANTO else '7 dias nas capitais: 892 mm previstos'}],
     'l': 'CEMADEN · 1.324 pluviômetros<style>.painel .rk .r .nm{flex:0 0 18%}</style>'},
    {'ini': a11, 'fim': a12, 'k': 'COMENTA AQUI',
     'itens': [{'t': em('f11', 'região'), 'txt': 'Sua região?'}, {'t': em('f11', 'cidade'), 'txt': 'Sua cidade?'}]},
]
for p in paineis:
    c = p.get('contador')
    if c:
        assert p['ini'] <= c['ini'] < c['ini'] + c['dur'] < p['fim'], p['k']

fontes += [
    {'ini': a4, 'fim': a5, 'html': '<b>INPE Queimadas</b> · AQUA_M-T · 28/11 UTC'},
    {'ini': a5, 'fim': a6, 'html': '<b>NOAA METAR</b> · SBTE · 28/11 às 19h UTC'},
    {'ini': a6, 'fim': a7, 'html': '<b>CEMADEN/CENAD</b> · briefing 28/11, 10h25 BRT'},
    {'ini': a7, 'fim': a8, 'html': '<b>INMET 56526</b> · amarelos 56532 (chuva) e 56533 (baixa umidade)<br><b>Open-Meteo</b> · Rio de Janeiro · 29/11'},
    {'ini': a8, 'fim': a9, 'html': '<b>INMET 56527</b> · 30/11<br><b>Open-Meteo</b> · Porto Velho · 30/11'},
    {'ini': a9, 'fim': a10, 'html': '<b>Open-Meteo</b> · 29/11–05/12 · 27 capitais<br>Sáb 175 mm · Norte 334,4 mm · Teresina até 39,6 °C'},
    {'ini': a10, 'fim': a11, 'html': '<b>CEMADEN</b> · mm·estação<br><b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a11, 'fim': a12, 'html': f'CLIMA 24 H · {DATA}'},
]
cta = {'ini': a12, 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
ids_inmet = ', '.join(str(a['id']) for a in (laranja, intensa, seco, tempestade))


cores = {**dict.fromkeys(('chuva', 'milimetros', 'pluviometro', 'pluviometros', 'somados'), AZUL),
         **dict.fromkeys(('laranja', 'intensa', 'alerta', 'focos'), LARANJA),
         **dict.fromkeys(('alagamentos', 'calor', 'graus'), VERMELHO),
         **dict.fromkeys(('comenta', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'campestre', 'rochedo', 'para', 'teresina', 'norte', 'sul', 'uruguai',
           'sao', 'borja', 'uruguaiana', 'minas', 'paulo', 'rio', 'rj', 'gerais'}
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
    'marca': 'INEMA · CLIMA 24 H', 'selo': 'CEMADEN · INMET · INPE · ' + DATA[:5],
    'camera': camera, 'sat': sat, 'estados': estados, 'imagens': imagens, 'pontos': pontos, 'pinos': pinos,
    'hero': hero, 'paineis': sorted(paineis, key=lambda p: p['ini']), 'cta': cta, 'fontes': sorted(fontes, key=lambda f: f['ini']), 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';')
print(f'cena.js · {DUR} s · {len(legenda)} blocos · IR {len(quadros)} quadros · '
      f'INMET {ids_inmet} · INPE {ref} · previsão {total7} mm')
