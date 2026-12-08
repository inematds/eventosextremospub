#!/usr/bin/env python3
"""Gera a cena vertical de 08/12/2026. --canto usa os tempos do avatar."""
import csv, difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

AQUI = Path(__file__).resolve().parent
DATA = "08/12/2026"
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
DIA = '2026-12-08'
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
assert (brasil, len(sensores)) == (12211.92, 1695)
assert [(uf, round(v, 2)) for uf, v in ranking] == [('SP', 3819.90), ('MG', 3065.95), ('RS', 1178.00)]
locais = {
    # Pinos nas sedes municipais. Os valores são das estações identificadas abaixo.
    'f3': ('Cruzeiro do Sul', -51.99, -29.51, 7649, 123.2, 'mediu'),
    'f4': ('Mineiros', -52.55, -17.57, 6859, 84.8, '84,8'),
    'f5': ('Calçoene', -50.95, 2.50, 17319, 80, '80'),
}
for cidade, _, _, sensor, valor, _ in locais.values():
    x, _, v = sensores[sensor]
    assert cidade.upper() == x['cidade'] and v == valor

avisos = json.loads((B / 'inmet_avisos_ativos.json').read_text())
corte_local = CORTE.astimezone(BRT).strftime('%Y-%m-%d %H:%M')
amanha = (CORTE.astimezone(BRT).date() + timedelta(days=1)).isoformat()


def aviso(grupo, tipo, severidade, valido):
    item, = [a for a in avisos[grupo] if a['descricao'] == tipo
             and a['severidade'] == severidade and not a['encerrado'] and valido(a)]
    return item


def vigente(a):
    return a['inicio'] <= corte_local < a['fim']


def comeca_amanha(a):
    return a['inicio'].startswith(amanha)


amarelo = aviso('hoje', 'Tempestade', 'Perigo Potencial', vigente)
amarelo_amanha = aviso('futuro', 'Tempestade', 'Perigo Potencial', comeca_amanha)
laranja_amanha = aviso('futuro', 'Tempestade', 'Perigo', comeca_amanha)


def municipios(item):
    return len(set(filter(None, item['geocodes'].split(','))))


assert [(a['id'], municipios(a)) for a in (amarelo, amarelo_amanha, laranja_amanha)] == [
    (56617, 3087), (56628, 3183), (56629, 1064),
]
assert set(laranja_amanha['estados'].split(',')) == {
    'Paraná', 'Santa Catarina', 'Rio Grande do Sul', 'Mato Grosso do Sul',
}
assert '60-100 km/h' in laranja_amanha['riscos'][0] and 'granizo' in laranja_amanha['riscos'][0]
assert len(amarelo['estados'].split(',')) == 18

focos = {}
deteccoes = maranhao = para = aqua_ref = 0
with (B / 'inpe_focos_diario_br_20261207.csv').open() as f:
    for linha in csv.DictReader(f):
        assert linha['data_hora_gmt'].startswith('2026-12-07')
        aqua_ref += linha['satelite'] == 'AQUA_M-T'
        if linha['satelite'] != 'GOES-19':
            continue
        deteccoes += 1
        maranhao += linha['estado'] == 'MARANHÃO'
        para += linha['estado'] == 'PARÁ'
        lat, lon = float(linha['lat']), float(linha['lon'])
        focos.setdefault(linha['estado'], {}).setdefault((round(lat / .05), round(lon / .05)), [lon, lat])
assert (deteccoes, maranhao, para, aqua_ref) == (1972, 664, 680, 1453)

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
assert total7 == 902.3
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2026-12-14', 181.2)
assert max(regioes, key=regioes.get) == 'N' and regioes['N'] == 271.1
assert max(d['tmax_pico'] for d in dias) == [40.4, 'Teresina']

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
assert len(capitais) == 27
for i, dia in enumerate(dias):
    assert abs(sum(c['daily']['precipitation_sum'][i] for c in capitais) - dia['soma_chuva_mm']) < .2
sao_paulo, = [c for c in capitais if -24 < c['latitude'] < -23 and -47 < c['longitude'] < -46]
assert sao_paulo['daily']['time'][:2] == [DIA, amanha]
assert sao_paulo['daily']['precipitation_sum'][:2] == [3.1, 8.3]

br = (-53.5, -13.5, 3.18)
regente = (-51.30, -22.22, 3.9)
monte_mor = (-47.32, -22.95, 3.9)
muda_monte_mor = em('f2', 'Monte')
muda_brasil = em('f6', 'Brasil')
vistas = {
    'f1': br, 'f2': regente, 'f6': (-45.3, -5.0, 3.88),
    'f7': (-52.4, -15.1, 3.25), 'f8': (-52.3, -26.1, 3.68),
    'f9': br, 'f10': br, 'f11': br, 'f12': br,
}
for fid, (_, lon, lat, *_) in locais.items():
    vistas[fid] = (lon, lat, 3.83)
mudancas = {'f2': (muda_monte_mor, monte_mor), 'f6': (muda_brasil, br)}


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
assert horas == [
    (datetime(2026, 12, 7, 8) + timedelta(minutes=30*i)).strftime('%Y-%m-%dT%H:%M:%SZ')
    for i in range(49)
]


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
           'ini': 0, 'fim': ini('f2'), 'dur': max(.5, ini('f2')-.3), 'alfa': .89, 'rotulo': 'GOES-19 · IR · 07/12 05h–08/12 05h BRT'},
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
    estado('abertura-rs', ['RS'], -.7, a2, [60, 150, 255], .40),
    estado('abertura-sp', ['SP'], -.7, a2, [251, 146, 60], .28),
    estado('impacto-sp', ['SP'], a2, a3, [251, 146, 60]),
    estado('focos-ma', ['MA'], a6, muda_brasil, [251, 146, 60], .40),
    estado('norte-previsto', ['AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO'],
           em('f9', 'Norte'), a10, [45, 212, 191], .32),
    estado('maiores-somas', [uf for uf, _ in ranking], a10, a11, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60)}
for a, inicio, fim_aviso in [(amarelo, a7, a8), (amarelo_amanha, a8, a9), (laranja_amanha, a8, a9)]:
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
                    'fim': fim_aviso, 'alfa': .29 if a['severidade'] == 'Perigo Potencial' else .82})

pinos = [
    pin('Regente Feijó (SP)', 'Imóveis alagados', *regente[:2], a2+.45, muda_monte_mor),
    pin('Monte Mor (SP)', 'Rio Capivari', *monte_mor[:2], muda_monte_mor+.42, a3-.12),
]
paineis = []
fontes = [
    {'ini': 0, 'fim': a2, 'html': '<b>CEMADEN · CNN Brasil · INMET 56629</b> | NASA GIBS / GOES-19'},
]
for fid, (cidade, lon, lat, sensor, valor, palavra) in locais.items():
    x, t, _ = sensores[sensor]
    a, b = ini(fid), seguinte(fid)
    estados.append(estado(fid, [x['uf']], a, b, [60, 150, 255]))
    pinos.append(pin(f'{cidade} ({x["uf"]})', 'Pluviômetro CEMADEN', lon, lat, a+.50, b-.12))
    paineis.append({'ini': a, 'fim': b, 'k': f'CHUVA MEDIDA · {cidade}',
                    'contador': contagem(valor, 'MM EM 24 H', em(fid, palavra), a, dec=int(valor != int(valor))),
                    'l': x['nomeestacao']})
    fontes.append({'ini': a, 'fim': b, 'html': f'<b>CEMADEN</b> · sensor {sensor} · {b_rt(t)} BRT'})

pontos = []
for uf, pts in focos.items():
    dados = [{'p': p, 'i': i} for i, p in enumerate(pts.values())]
    pontos.append({'id': uf, 'ini': a6 if uf == 'MARANHÃO' else muda_brasil, 'fim': a7,
                   'dados': dados, 'dur': 1.15, 'raio': 3, 'cor': [255, 100, 26]})

hero = [{
    'ini': 0, 'fim': a2-.05,
    'html': f'<div class="t1" style="font-size:116px;margin-bottom:18px">{DATA}</div>'
            '<div class="t3" style="font-size:122px;margin-top:0">123,2 MM</div>'
            '<div class="t4">CHUVA EM 24 H · CRUZEIRO DO SUL (RS)</div>'
            '<div class="t4" style="margin-top:18px;color:#fb923c">Quarta com aviso laranja no Sul e em parte de MS</div>',
}]
paineis += [
    {'ini': a2, 'fim': muda_monte_mor, 'k': 'ALAGAMENTOS · REGENTE FEIJÓ',
     'contador': contagem(5, 'DESALOJADOS', em('f2', '5'), a2, LARANJA),
     'l': 'Balanço de segunda-feira'},
    {'ini': muda_monte_mor, 'fim': a3, 'k': 'MONTE MOR (SP)',
     'itens': [{'t': em('f2', 'Capivari'), 'txt': 'Rio Capivari transbordou'}]},
    {'ini': a6, 'fim': muda_brasil, 'k': 'FOCOS DE CALOR · MARANHÃO',
     'contador': contagem(maranhao, 'DETECÇÕES', em('f6', '664'), a6, LARANJA),
     'l': 'GOES-19 · 07/12 UTC'},
    {'ini': muda_brasil, 'fim': a7, 'k': 'FOCOS DE CALOR · BRASIL',
     'contador': contagem(deteccoes, 'DETECÇÕES', em('f6', '1.972'), muda_brasil, LARANJA),
     'l': 'GOES-19 · 07/12 UTC'},
    {'ini': a7, 'fim': a8, 'k': 'TERÇA · TEMPESTADE · AVISO AMARELO',
     'contador': contagem(municipios(amarelo), 'MUNICÍPIOS', em('f7', '3.087'), a7, AMARELO),
     'l': 'Até 23h59 BRT · áreas de 18 UFs'},
    {'ini': a8, 'fim': a9, 'k': 'QUARTA · AVISO LARANJA · VENTO DE ATÉ',
     'contador': contagem(100, 'KM/H', em('f8', '100'), a8, LARANJA),
     'l': '1.064 municípios · risco de granizo'},
    {'ini': a9, 'fim': a10, 'k': 'CHUVA PREVISTA · 7 DIAS' if CANTO else 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(int(total7), 'MM SOMADOS', em('f9', 'dias'), a9),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [6], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a9+.20, 'dur': 1.6,
                 'linha': {'nome': 'Máx. média (°C)<style>.graf circle+text{display:none}</style>',
                           'cor': VERMELHO, 'v': [d['tmax_media'] for d in dias]}},
     'itens': [] if CANTO else [
         {'t': em('f9', 'Segunda'), 'txt': 'Seg 14/12 · 181,2 mm somados'},
         {'t': em('f9', 'Norte'), 'txt': 'Norte · 271,1 mm somados'},
         {'t': em('f9', 'Teresina'), 'txt': 'Teresina · máxima de 40,4 °C'},
     ],
     'l': 'Open-Meteo · soma dos pontos das capitais'},
    {'ini': a10, 'fim': a11, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(int(brasil), 'MM·ESTAÇÃO', em('f10', '12.211'), a10),
     'ranking': {'itens': [{'nome': uf, 'v': int(round(v, 2))} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a10+.3, 'dur': 1.0},
     'itens': [{'t': em('f10', '902'), 'txt': '7 dias nas capitais · 902 mm previstos'}],
     'l': 'CEMADEN · 1.695 pluviômetros<style>.painel .rk .r .nm{flex:0 0 18%}'
          'body.cn .painel .n{font-size:76px}body.cn .painel .u{font-size:24px}'
          'body.cn .painel .itens div{font-size:28px}</style>'},
    {'ini': a11, 'fim': a12, 'k': 'COMENTA AQUI',
     'itens': [{'t': em('f11', 'região'), 'txt': 'Sua região?'}, {'t': em('f11', 'cidade'), 'txt': 'Sua cidade?'}]},
]
for p in paineis:
    c = p.get('contador')
    if c:
        assert p['ini'] <= c['ini'] < c['ini'] + c['dur'] < p['fim'], p['k']

fontes += [
    {'ini': a2, 'fim': muda_monte_mor, 'html': '<b>CNN Brasil · Corpo de Bombeiros</b> · atualização 07/12, 13h22 BRT'},
    {'ini': muda_monte_mor, 'fim': a3, 'html': '<b>Agência Brasil · Defesa Civil Municipal</b> · 07/12'},
    {'ini': a6, 'fim': a7, 'html': '<b>INPE Queimadas</b> · GOES-19 · 07/12 UTC'},
    {'ini': a7, 'fim': a8, 'html': '<b>INMET 56617</b> | <b>Open-Meteo</b> · São Paulo: 3,1 mm hoje · 8,3 mm amanhã, previstos'},
    {'ini': a8, 'fim': a9, 'html': '<b>INMET 56629 (laranja) · 56628 (amarelo)</b> · 09/12, até 23h59 BRT'},
    {'ini': a9, 'fim': a10, 'html': '<b>Open-Meteo</b> · 08–14/12 · soma em 27 capitais'
                                     + (' · Seg: 181,2 mm · N: 271,1 mm · Teresina: 40,4 °C' if CANTO else '')},
    {'ini': a10, 'fim': a11, 'html': '<b>CEMADEN</b> · mm·estação por UF | <b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a11, 'fim': a12, 'html': f'CLIMA 24 H · {DATA}'},
]
cta = {'ini': a12, 'fim': DUR + .3, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
ids_inmet = ', '.join(str(a['id']) for a in (amarelo, amarelo_amanha, laranja_amanha))

cores = {**dict.fromkeys(('chuva', 'milimetros', 'pluviometro', 'pluviometros', 'somados'), AZUL),
         **dict.fromkeys(('laranja', 'aviso', 'vento', 'deteccoes', 'granizo', 'tempestade', 'desalojados'), LARANJA),
         **dict.fromkeys(('graus',), VERMELHO),
         **dict.fromkeys(('comenta', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'cruzeiro', 'regente', 'feijo', 'capivari', 'mineiros', 'goias', 'calcoene',
           'amapa', 'maranhao', 'brasil', 'teresina', 'norte'}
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
      f'INMET {ids_inmet} · INPE/GOES-19 {deteccoes} · previsão {total7} mm')
