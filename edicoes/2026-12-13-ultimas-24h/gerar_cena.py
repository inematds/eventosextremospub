#!/usr/bin/env python3
"""Gera a cena vertical de 13/12/2026. --canto usa os tempos do avatar."""
import csv, difflib, json, re, sys, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

AQUI = Path(__file__).resolve().parent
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
DIA = '2026-12-13'
DATA = datetime.fromisoformat(DIA).strftime('%d/%m/%Y')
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
    if CORTE - timedelta(hours=6) < t <= CORTE and valor >= 0:
        assert x['idestacao'] not in sensores
        sensores[x['idestacao']] = (x, t, valor)
        soma[x['uf']] = soma.get(x['uf'], 0) + valor

brasil = round(sum(soma.values()), 2)
ranking = sorted(soma.items(), key=lambda x: -x[1])[:3]
assert (brasil, len(sensores)) == (12164.74, 1812)
assert [(uf, round(v, 2)) for uf, v in ranking] == [('MG', 3875.26), ('RS', 1980.0), ('SP', 1302.67)]
assert R['cemaden']['soma_mm_estacoes'] == 12722.4  # Inclui leituras com carimbo posterior ao corte.
locais = {
    # Coordenadas municipais da base geo/municipios.csv.
    'f2': ('Salvador', -38.5011, -12.9718, 13558, 87, '87'),
    'f3': ('Quaraí', -56.4483, -30.384, 17900, 75.2, '75,2'),
    'f4': ('Rio Preto', -43.8293, -22.0861, 19516, 56, '56'),
    'f5': ('Petrolina de Goiás', -49.3364, -16.0968, 18211, 56.4, '56,4'),
}
for cidade, _, _, sensor, valor, _ in locais.values():
    x, _, v = sensores[sensor]
    assert cidade.upper() == x['cidade'] and v == valor

paraitinga = (-45.3109, -23.222)
ijui = (-53.92, -28.388)
santarem = (-54.6996, -2.43849)
teresina = (-42.8034, -5.09194)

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
laranja = aviso('hoje', 'Tempestade', 'Perigo', vigente)
calor = aviso('hoje', 'Onda de Calor', 'Grande Perigo', vigente)
amarelo_amanha = aviso('futuro', 'Tempestade', 'Perigo Potencial', comeca_amanha)
laranja_amanha = aviso('futuro', 'Tempestade', 'Perigo', comeca_amanha)


def municipios(item):
    return len(set(filter(None, item['geocodes'].split(','))))


assert [(a['id'], municipios(a)) for a in
        (amarelo, laranja, calor, amarelo_amanha, laranja_amanha)] == [
    (56688, 2793), (56671, 769), (56663, 147), (56686, 1799), (56690, 838),
]
ufs_laranja_amanha = {'Santa Catarina', 'Rio Grande do Sul', 'Paraná'}
assert set(laranja['estados'].split(',')) == ufs_laranja_amanha | {'Mato Grosso do Sul'}
assert set(laranja_amanha['estados'].split(',')) == ufs_laranja_amanha
assert laranja_amanha['fim'] == '2026-12-14 12:00'
assert set(calor['estados'].split(',')) == {'Bahia', 'Tocantins', 'Piauí', 'Minas Gerais', 'Goiás'}
assert calor['fim'] == '2026-12-14 23:59'
for a in (laranja, laranja_amanha):
    assert '60-100 km/h' in a['riscos'][0] and 'granizo' in a['riscos'][0]

ontem = CORTE.astimezone(BRT).date() - timedelta(days=1)
focos = {}
deteccoes = para = 0
with (B / f'inpe_focos_diario_br_{ontem:%Y%m%d}.csv').open() as f:
    for linha in csv.DictReader(f):
        assert linha['data_hora_gmt'].startswith(ontem.isoformat())
        if linha['satelite'] != 'GOES-19':
            continue
        deteccoes += 1
        para += linha['estado'] == 'PARÁ'
        lat, lon = float(linha['lat']), float(linha['lon'])
        focos.setdefault(linha['estado'], {}).setdefault(
            (round(lat / .05), round(lon / .05)), [lon, lat])
assert (deteccoes, para) == (3423, 1252)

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
assert total7 == 855.8
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2026-12-16', 185.9)
assert max(regioes, key=regioes.get) == 'CO' and regioes['CO'] == 218.9
pico_calor = max(dias, key=lambda d: d['tmax_pico'][0])
assert pico_calor['dia'] == '2026-12-16' and pico_calor['tmax_pico'] == [39.9, 'Teresina']

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
assert len(capitais) == 27
for i, dia in enumerate(dias):
    assert abs(sum(c['daily']['precipitation_sum'][i] for c in capitais) - dia['soma_chuva_mm']) < .2
porto_alegre = [d for d in R['openmeteo_capitais']['linhas'] if d['cap'] == 'Porto Alegre']
assert [d['dia'] for d in porto_alegre[:2]] == [DIA, amanha]
assert [d['chuva'] for d in porto_alegre[:2]] == [1.4, 27.9]

br = (-53.5, -14.0, 3.05)
muda_brasil = em('f6', 'Brasil')
muda_rio_preto = em('f4', 'Rio', 2)
vistas = {
    'f1': (-49.5, -19.0, 3.20), 'f6': (*santarem, 3.57),
    'f7': (-51.5, -20.4, 3.25), 'f8': (-53.3, -27.4, 3.65),
    'f9': (-51.5, -8.5, 3.12), 'f10': (-48.6, -20.0, 3.20),
    'f11': br, 'f12': br,
}
for fid, (_, lon, lat, *_) in locais.items():
    vistas[fid] = (lon, lat, 3.63)
rio_preto = vistas['f4']
vistas['f4'] = (*paraitinga, 3.66)
mudancas = {'f4': (muda_rio_preto, rio_preto), 'f6': (muda_brasil, br)}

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
datas_ir = [datetime.fromisoformat(h) for h in horas]
assert len(datas_ir) == 49 and datas_ir[0].isoformat() == '2026-12-12T08:00:00+00:00'
assert datas_ir[-1].isoformat() == '2026-12-13T08:00:00+00:00'
assert all(timedelta(minutes=30) <= b-a <= timedelta(hours=1)
           for a, b in zip(datas_ir, datas_ir[1:]))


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
           'ini': 0, 'fim': ini('f2'), 'dur': max(.5, ini('f2')-.3), 'alfa': .89, 'rotulo': 'GOES-19 · IR · 12/12 05h–13/12 05h BRT'},
}


def seguinte(fid):
    return ini(f'f{int(fid[1:])+1}')


def estado(id_, ufs, a, b, cor, alfa=.28):
    return {'id': id_, 'ufs': ufs, 'ini': a, 'fim': b, 'cor': cor, 'alfa': alfa}


def pin(nome, sub, lon, lat, a, b, h=46):
    return {'nome': nome, 'sub': sub, 'lon': lon, 'lat': lat, 'ini': a, 'fim': b, 'h': h}


def contagem(valor, unid, fim_anim, inicio_painel, cor=AZUL, dec=0):
    inicio = max(inicio_painel, fim_anim - 1)
    return {'de': 0, 'ate': valor, 'unid': unid, 'ini': inicio, 'dur': max(.1, fim_anim-inicio),
            'cor': cor, 'dec': dec}


a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12 = (ini(f'f{i}') for i in range(2, 13))
estados = [
    estado('abertura-ba', ['BA'], -.7, a2, [60, 150, 255], .34),
    estado('abertura-rs', ['RS'], -.7, a2, [251, 146, 60], .34),
    estado('paraitinga-sp', ['SP'], a4, muda_rio_preto, [60, 150, 255]),
    estado('focos-pa', ['PA'], a6, muda_brasil, [251, 146, 60], .40),
    estado('centro-oeste-previsto', ['GO', 'MT', 'MS', 'DF'],
           em('f9', 'Centro-Oeste'), a10, [251, 146, 60], .37),
    estado('maiores-somas', [uf for uf, _ in ranking], a10, a11, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60), 'Grande Perigo': (255, 42, 31)}
for a, inicio, fim_aviso in [
    *((aviso_, a7, a8) for aviso_ in (amarelo, laranja, calor)),
    *((aviso_, a8, a9) for aviso_ in (amarelo_amanha, laranja_amanha, calor)),
]:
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
    if not any(i['src'] == src for i in imagens):
        img.save(AQUI / src)
    imagens.append({'src': src, 'bbox': [x0, y0, x1, y1], 'ini': inicio,
                    'fim': fim_aviso, 'alfa': .29 if a['severidade'] == 'Perigo Potencial' else .82})

pinos = [
    pin('São Luiz do Paraitinga (SP)', 'Rio Paraitinga', *paraitinga, a4+.4, muda_rio_preto-.12),
    pin('Santarém (PA)', 'Atendimentos ligados à fumaça', *santarem, a6+.38, muda_brasil-.12, h=30),
    pin('Ijuí (RS)', 'Área de Missões / Noroeste', *ijui, a8+.7, a9-.12, h=26),
    pin('Teresina (PI)', 'Pico previsto · 16/12', *teresina,
        em('f9', 'Teresina'), a10-.12, h=22),
]
paineis = [
    {'ini': a4, 'fim': muda_rio_preto, 'k': 'RIO PARAITINGA · INTERIOR DE SP',
     'itens': [{'t': a4, 'txt': 'RIO TRANSBORDOU'}],
     'l': 'Na noite de sexta · via marginal atingida'},
]
fontes = [
    {'ini': 0, 'fim': a2, 'html': '<b>CEMADEN · INMET</b> | NASA GIBS / GOES-19'},
    {'ini': a4, 'fim': muda_rio_preto, 'html': '<b>Defesa Civil SP / Agência Brasil</b> · boletim de 12/12'},
]
for fid, (cidade, lon, lat, sensor, valor, palavra) in locais.items():
    x, t, _ = sensores[sensor]
    a, b = (muda_rio_preto if fid == 'f4' else ini(fid)), seguinte(fid)
    estados.append(estado(fid, [x['uf']], a, b, [60, 150, 255]))
    rotulo_pin = 'Estação Doron' if fid == 'f2' else 'Pluviômetro CEMADEN'
    pinos.append(pin(f'{cidade} ({x["uf"]})', rotulo_pin, lon, lat, a+.44, b-.12, h=34))
    paineis.append({'ini': a, 'fim': b, 'k': f'CHUVA MEDIDA · {cidade}',
                    'contador': contagem(valor, 'MM EM 24 H', em(fid, palavra), a, dec=int(valor % 1 != 0)),
                    'l': f'<style>body.cn .painel .n{{font-size:83px}}</style>{x["nomeestacao"]}'})
    fontes.append({'ini': a, 'fim': b, 'html': f'<b>CEMADEN</b> · estação {sensor} · {b_rt(t)} BRT'})

pontos = []
for uf, pts in focos.items():
    dados = [{'p': p, 'i': i} for i, p in enumerate(pts.values())]
    pontos.append({'id': uf, 'ini': muda_brasil, 'fim': a7,
                   'dados': dados, 'dur': 1.15, 'raio': 3, 'cor': [255, 100, 26]})

hero = [{
    'ini': 0, 'fim': a2,
    'html': f'<div class="t1" style="font-size:116px;margin-bottom:18px">{DATA}</div>'
            '<div class="t3" style="font-size:139px;margin-top:0">87 MM</div>'
            '<div class="t4">EM 24 H EM SALVADOR</div>'
            '<div class="t4" style="margin-top:18px;font-size:37px;color:#fb923c">'
            'Risco de tempestade no Sul</div>',
}]
compacto = ('<style>body.cn .painel .n{font-size:76px}body.cn .painel .u{font-size:24px}'
            '.painel .itens div{font-size:38px}body.cn .painel .itens div{font-size:26px}</style>')
paineis += [
    {'ini': a6, 'fim': muda_brasil, 'k': 'FUMAÇA · SANTARÉM',
     'contador': contagem(72, 'ATENDIMENTOS', em('f6', '72'), a6, LARANJA),
     'l': 'Sintomas ligados à fumaça · boletim de sábado' + compacto},
    {'ini': muda_brasil, 'fim': a7, 'k': 'FOCOS DE CALOR · BRASIL',
     'contador': contagem(deteccoes, 'DETECÇÕES', em('f6', '3.423'), muda_brasil, LARANJA),
     'l': f'Pará: {para:,} detecções · GOES-19 · 12/12 UTC'.replace(',', '.') + compacto},
    {'ini': a7, 'fim': a8, 'k': 'DOMINGO · AVISO LARANJA DE TEMPESTADE',
     'contador': contagem(4, 'ESTADOS', em('f7', '4'), a7, LARANJA),
     'itens': [{'t': em('f7', 'granizo'), 'txt': 'Risco de granizo em 769 municípios'},
               {'t': em('f7', 'vermelho'), 'txt': 'Vermelho · calor em 147 municípios'}],
     'l': 'Tempestades em áreas de PR, SC, RS e MS' + compacto},
    {'ini': a8, 'fim': a9, 'k': 'SEGUNDA · CHUVA PODE PASSAR DE',
     'contador': contagem(120, 'MM EM 12 H', em('f8', '120'), a8),
     'itens': [{'t': em('f8', 'pontos'), 'txt': 'Missões, Noroeste, Norte e Centro (RS)'}],
     'l': 'INMET · aviso laranja em áreas de RS, SC e PR até 12h' + compacto},
    {'ini': a9, 'fim': a10, 'k': 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(total7, 'MM SOMADOS', em('f9', 'Quarta'), a9, dec=1),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a9+.20, 'dur': 1.6,
                 'linha': {'nome': 'Máx. média (°C)<style>.graf circle+text{display:none}</style>',
                           'cor': VERMELHO, 'v': [d['tmax_media'] for d in dias]}},
     'itens': [] if CANTO else [
         {'t': em('f9', 'Quarta'), 'txt': 'Qua 16/12 · 185,9 mm somados'},
         {'t': em('f9', 'Centro-Oeste'), 'txt': 'Capitais do Centro-Oeste · 218,9 mm'},
         {'t': em('f9', 'Teresina'), 'txt': 'Teresina · máxima prevista de 39,9 °C'},
     ],
     'l': 'Open-Meteo · soma nos pontos das capitais' + compacto},
    {'ini': a10, 'fim': a11, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(int(brasil), 'MM·ESTAÇÃO', em('f10', '12.164'), a10),
     'ranking': {'itens': [{'nome': uf, 'v': int(v)} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a10+.3, 'dur': 1.0},
     'itens': [{'t': em('f10', '855'), 'txt': '27 capitais · 855 mm previstos em 7 dias'}],
     'l': 'CEMADEN · 1.812 pluviômetros<style>.painel .rk .r .nm{flex:0 0 18%}</style>' + compacto},
    {'ini': a11, 'fim': a12, 'k': 'COMENTA AQUI',
     'itens': [{'t': em('f11', 'cidade'), 'txt': 'Como está o clima na sua cidade?'}],
     'l': compacto},
]
for p in paineis:
    c = p.get('contador')
    if c:
        assert p['ini'] <= c['ini'] < c['ini'] + c['dur'] < p['fim'], p['k']

fontes += [
    {'ini': a6, 'fim': muda_brasil, 'html': '<b>Prefeitura de Santarém / Agência Brasil</b> · 12/12'},
    {'ini': muda_brasil, 'fim': a7, 'html': '<b>INPE Queimadas</b> · GOES-19 · 12/12 UTC'},
    {'ini': a7, 'fim': a8, 'html': '<b>INMET 56671 · 56663 · 56688</b> | <b>Defesa Civil RS</b> · risco de temporais'},
    {'ini': a8, 'fim': a9, 'html': '<b>Defesa Civil RS</b> · previsão | <b>Open-Meteo</b> · Porto Alegre: 27,9 mm previstos'},
    {'ini': a9, 'fim': a10, 'html': '<b>Open-Meteo</b> · 13–19/12 · soma em 27 capitais'
                                     + (' · Qua: 185,9 mm · Centro-Oeste: 218,9 mm · Teresina: 39,9 °C' if CANTO else '')},
    {'ini': a10, 'fim': a11, 'html': '<b>CEMADEN</b> · mm·estação por UF | <b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a11, 'fim': a12, 'html': f'CLIMA 24 H · {DATA}'},
]
cta = {'ini': a12, 'fim': DUR + .3, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
ids_inmet = ', '.join(str(a['id']) for a in (laranja, amarelo, calor, laranja_amanha, amarelo_amanha))

cores = {**dict.fromkeys(('chuva', 'milimetros', 'pluviometro', 'pluviometros', 'somados'), AZUL),
         **dict.fromkeys(('laranja', 'aviso', 'deteccoes', 'granizo', 'tempestade', 'temporal'), LARANJA),
         **dict.fromkeys(('graus', 'calor', 'vermelho'), VERMELHO),
         **dict.fromkeys(('comenta', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'doron', 'salvador', 'quarai', 'paraitinga', 'petrolina', 'goias',
           'para', 'brasil', 'teresina', 'centrooeste', 'minas', 'santarem'}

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
    'padding_topo': 560, 'padding_baixo': 640 if CANTO else 820, 'duracao': DUR,
    'marca': 'INEMA · CLIMA 24 H', 'selo': 'CEMADEN · INMET · ' + DATA[:5],
    'camera': camera, 'sat': sat, 'estados': estados, 'imagens': imagens, 'pontos': pontos, 'pinos': pinos,
    'hero': hero, 'paineis': sorted(paineis, key=lambda p: p['ini']), 'cta': cta, 'fontes': sorted(fontes, key=lambda f: f['ini']), 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';')
print(f'cena.js · {DUR} s · {len(legenda)} blocos · IR {len(quadros)} quadros · '
      f'INMET {ids_inmet} · INPE/GOES-19 {deteccoes} · previsão {total7} mm')
