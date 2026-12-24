#!/usr/bin/env python3
"""Gera a cena vertical de 24/12/2026. --canto usa os tempos do avatar."""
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
DIA = '2026-12-24'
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
ranking = sorted(((uf, round(v, 2)) for uf, v in soma.items()), key=lambda x: -x[1])[:3]

assert (brasil, len(sensores)) == (4361.87, 753)
assert ranking == [
    ('RS', 1145.8), ('SP', 1115.65), ('AM', 404.1),
]
assert R['cemaden']['soma_mm_estacoes'] == 4555.5  # inclui leituras posteriores ao corte
locais = [
    # Centroides municipais de geo/municipios.csv.
    ('f4', "Sant'Ana do Livramento", -55.5392, -30.8773, 17051, 75.8, '75,8'),
    ('f5', 'Atalaia do Norte', -70.1967, -4.37055, 9681, 88.0, '88'),
]
titulo_curto = {"Sant'Ana do Livramento": 'LIVRAMENTO'}
for _, cidade, _, _, sensor, valor, _ in locais:
    x, _, v = sensores[sensor]
    assert cidade.upper() == x['cidade'] and v == valor
assert max(v for _, _, v in sensores.values()) == 88.0  # Atalaia do Norte é o maior registro

# Oeiras (PI): 42,9 °C em 23/12 até 16h (INMET, levantamento da Climatempo; pesquisa/noticias.md).
# Rio: nível 5 de calor pela 1ª vez (g1) e 41 °C no aeroporto de Jacarepaguá (METAR SBJR).
# MS: 65 cidades atingidas, quase mil desalojados e 2 vítimas até 23/12 (g1 MS).
oeiras = (-42.1283, -7.01915)
jacarepagua = (-43.37, -22.987)
ms = (-54.6295, -20.4486)  # Campo Grande, centro do estado
cuiaba = (-56.0974, -15.601)
metar = json.loads((B / 'noaa_metar_brasil_24h.json').read_text())


def tmax_metar(icao):
    return max((o['temp'], o['rawOb'].split()[2]) for o in metar
               if o['icaoId'] == icao and o['temp'] is not None)


assert tmax_metar('SBJR') == (41, '231500Z')  # 12h BRT de quarta

avisos = json.loads((B / 'inmet_avisos_ativos.json').read_text())
corte_local = CORTE.astimezone(BRT).strftime('%Y-%m-%d %H:%M')
amanha = (CORTE.astimezone(BRT).date() + timedelta(days=1)).isoformat()


def aviso(grupo, tipo, severidade, valido):
    item, = [a for a in avisos[grupo] if a['descricao'] == tipo
             and a['severidade'] == severidade and not a['encerrado'] and valido(a)]
    return item


def vigente(a):
    return a['inicio'] <= corte_local < a['fim']


def municipios(item):
    return len(set(filter(None, item['geocodes'].split(','))))


vermelho = aviso('hoje', 'Onda de Calor', 'Grande Perigo', vigente)
laranja = aviso('hoje', 'Tempestade', 'Perigo', vigente)
amarelo_sul = aviso('hoje', 'Tempestade', 'Perigo Potencial',
                    lambda a: vigente(a) and a['fim'] == f'{DIA} 12:00')
amarelo_norte = aviso('hoje', 'Tempestade', 'Perigo Potencial',
                      lambda a: vigente(a) and a['fim'] == f'{DIA} 23:59')
natal_chuva = aviso('futuro', 'Acumulado de Chuva', 'Perigo',
                    lambda a: a['inicio'] == f'{amanha} 00:00')
natal_amarelo = aviso('futuro', 'Tempestade', 'Perigo Potencial',
                      lambda a: a['inicio'] == f'{amanha} 00:00' and municipios(a) > 1000)
avisos_edicao = (vermelho, laranja, amarelo_sul, amarelo_norte, natal_chuva, natal_amarelo)
assert [(a['id'], municipios(a)) for a in avisos_edicao] == [
    (56826, 2257), (56830, 70), (56828, 303), (56823, 139), (56812, 200), (56811, 1157),
]
assert (vermelho['inicio'], vermelho['fim']) == ('2026-12-23 12:25', '2026-12-28 18:00')  # segunda-feira
assert datetime.fromisoformat(vermelho['fim']).weekday() == 0
assert any('5ºC acima da média' in risco for risco in vermelho['riscos'])
assert laranja['fim'] == f'{DIA} 12:00'
assert natal_chuva['fim'] == f'{amanha} 23:59'
resumo_inmet = {a['id']: a['ufs'] for g in ('hoje', 'futuro') for a in R['inmet_avisos'][g]['avisos']}
assert resumo_inmet[laranja['id']] == {'RS': 70}
assert resumo_inmet[natal_chuva['id']] == {'RS': 200}
assert any('60-100 km/h' in risco and 'granizo' in risco for risco in laranja['riscos'])
assert any('50 a 100 mm/dia' in risco for risco in natal_chuva['riscos'])

ontem = CORTE.astimezone(BRT).date() - timedelta(days=1)
focos = {}
deteccoes = maranhao = 0
with (B / f'inpe_focos_diario_br_{ontem:%Y%m%d}.csv').open() as f:
    for linha in csv.DictReader(f):
        assert linha['data_hora_gmt'].startswith(ontem.isoformat())
        if linha['satelite'] != 'GOES-19':
            continue
        deteccoes += 1
        maranhao += linha['estado'] == 'MARANHÃO'
        lat, lon = float(linha['lat']), float(linha['lon'])
        focos.setdefault(linha['estado'], {}).setdefault(
            (round(lat / .05), round(lon / .05)), [lon, lat])
assert (deteccoes, maranhao) == (2588, 598)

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
assert dias[0]['tmax_pico'] == [39.3, 'Cuiabá']
assert dias[1]['tmax_pico'] == [41.3, 'Cuiabá']
assert [d['por_regiao_mm']['S'] for d in dias[:2]] == [8.8, 8.0]
for i, d in enumerate(dias):
    assert abs(sum(s['v'][i] for s in series) - d['soma_chuva_mm']) < .2
for s in series:
    assert abs(sum(s['v']) - regioes[s['nome']]) < .2
assert total7 == 541.0
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2026-12-27', 146.9)
assert rotulos[3] == 'dom' and rotulos[1] == 'sex'
assert max(regioes, key=regioes.get) == 'N' and regioes['N'] == 244.7
maximas_medias = [d['tmax_media'] for d in dias]
pico_calor = max(dias, key=lambda d: d['tmax_pico'][0])
assert (pico_calor['dia'], pico_calor['tmax_pico']) == ('2026-12-25', [41.3, 'Cuiabá'])

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
assert len(capitais) == 27
for i, dia in enumerate(dias):
    assert abs(sum(c['daily']['precipitation_sum'][i] for c in capitais) - dia['soma_chuva_mm']) < .2

br = (-53.0, -14.0, 3.06)
sul = (-54.2, -29.6, 3.2)
calor = (-46.0, -15.5, 3.1)  # centro da área do aviso vermelho
muda_calor = em('f7', 'vermelho')
muda_cuiaba = em('f8', 'Cuiabá')
muda_vermelho = em('f1', 'vermelho')
muda_ms = em('f1', 'enchentes')
muda_rio = em('f2', 'Rio')
vista_ms = (*ms, 3.2)
vistas = {
    'f1': calor, 'f2': (*oeiras, 3.24), 'f3': vista_ms,
    'f6': sul, 'f7': sul, 'f8': (-54.0, -9.0, 3.13), 'f9': br, 'f10': br, 'f11': br,
    **{fid: (lon, lat, 3.24) for fid, _, lon, lat, *_ in locais},
}
mudancas = {
    'f1': [(muda_ms, vista_ms)],
    'f2': [(muda_rio, (*jacarepagua, 3.24))],
    'f7': [(muda_calor, calor)],
    'f8': [(muda_cuiaba, (*cuiaba, 3.24))],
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
    trocas = mudancas.get(fid, [])
    for i, (troca, proxima) in enumerate(trocas):
        antes = trocas[i-1][0] if i else a
        depois = trocas[i+1][0] if i + 1 < len(trocas) else b
        assert antes < troca < depois, fid
        camera.append(vista(troca - min(.32, (troca-antes)*.3), v, 5))
        v = proxima
        camera.append(vista(troca + min(.32, (depois-troca)*.3), v, 5))
    lon, lat, zoom = v
    camera.append(vista(b - min(.18, (b-a)/6), (lon, lat, zoom+.06), 6))
assert all(a['t'] < b['t'] for a, b in zip(camera, camera[1:]))

horas = json.loads((AQUI / 'sat/web/ir_tempos.json').read_text())
datas_ir = [datetime.fromisoformat(h) for h in horas]
inicio_ir = CORTE.replace(minute=0, second=0, microsecond=0) - timedelta(days=1)
grade_ir = [inicio_ir + timedelta(minutes=30 * i) for i in range(49)]
# A coleta pula imagens indisponíveis. Hoje vieram os 49 quadros da grade.
ausentes_ir = set()
assert datas_ir == [instante for instante in grade_ir if instante not in ausentes_ir]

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
           'ini': 0, 'fim': ini('f2'), 'dur': max(.5, ini('f2')-.3), 'alfa': .89, 'rotulo': f'GOES-19 · IR · {b_rt(datas_ir[0])} a {b_rt(datas_ir[-1])} BRT'},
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


a2, a3, a4, a5, a6, a7, a8, a9, a10, a11 = [ini(f'f{i}') for i in range(2, 12)]
estados = [
    estado('enchentes-ms-abre', ['MS'], muda_ms, a2, [94, 200, 255]),
    estado('calor-pi', ['PI'], a2, muda_rio, [255, 42, 31]),
    estado('calor-rj', ['RJ'], muda_rio, a3, [255, 42, 31]),
    estado('enchentes-ms', ['MS'], a3, a4, [94, 200, 255]),
    estado('norte-previsto', ['AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO'],
           em('f8', 'Norte'), muda_cuiaba, [45, 212, 191], .30),
    estado('cuiaba-prevista', ['MT'], muda_cuiaba, a9, [255, 42, 31], .25),
    estado('maiores-somas', [uf for uf, _ in ranking], a9, a10, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60), 'Grande Perigo': (255, 42, 31)}
alfa_aviso = {'Perigo Potencial': .29, 'Perigo': .82, 'Grande Perigo': .46}
for a, inicio, fim_aviso in [
    (vermelho, em('f1', 'Onda'), a2),
    (amarelo_sul, a6, a7), (amarelo_norte, a6, a7), (laranja, a6, a7),
    (natal_amarelo, a7, muda_calor), (natal_chuva, a7, muda_calor),
    (vermelho, muda_calor, a8),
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
                    'fim': fim_aviso, 'alfa': alfa_aviso[a['severidade']]})


pinos = [
    pin('Oeiras (PI)', 'Maior máxima do país em 23/12', *oeiras, a2+.42, muda_rio-.12, h=25),
    pin('Jacarepaguá (RJ)', 'Aeroporto · 41 °C às 12h', *jacarepagua, muda_rio+.42, a3-.12, h=25),
    pin('Cuiabá (MT)', 'Pico de calor previsto na sexta', *cuiaba, muda_cuiaba+.45, a9-.12, h=25),
]
paineis = []
fontes = [
    {'ini': 0, 'fim': a2, 'html': '<b>INMET 56826</b> · 24/12 | <b>g1 MS</b> · balanço até 23/12'},
]

for fid, cidade, lon, lat, sensor, valor, palavra in locais:
    x, t, _ = sensores[sensor]
    a, b = ini(fid), seguinte(fid)
    estados.append(estado(cidade, [x['uf']], a, b, [60, 150, 255]))
    pinos.append(pin(f'{cidade} ({x["uf"]})', 'Pluviômetro CEMADEN', lon, lat, a+.42, b-.12, h=26))
    paineis.append({'ini': a, 'fim': b, 'k': f'CHUVA MEDIDA · {titulo_curto.get(cidade, cidade)}',
                    'contador': contagem(valor, 'MM EM 24 H', em(fid, palavra), a, dec=1),
                    'l': f'Leitura às {t.astimezone(BRT):%Hh%M} BRT'
                         + '<style>body.cn .painel .n{font-size:83px}</style>'})
    fontes.append({'ini': a, 'fim': b, 'html': f'<b>CEMADEN</b> · estação {sensor} · {b_rt(t)} BRT'})

# Os focos do INPE ficaram fora do roteiro de hoje (pauta: calor e enchentes); a contagem segue conferida acima.
pontos = []

hero = [{
    'ini': 0, 'fim': a2,
    'html': f'<div class="t1" style="font-size:116px;margin-bottom:12px">{DATA}</div>'
            '<div class="t3" style="font-size:84px;margin-top:0;color:#ff2a1f">ONDA DE CALOR</div>'
            '<div class="t4" style="font-size:38px">ALERTA VERMELHO · 2.257 MUNICÍPIOS</div>'
            '<div class="t4" style="margin-top:18px;font-size:38px;color:#fff">ENCHENTES EM 65 CIDADES DE MS</div>',
}]

# A linha do motor reserva 2 °C abaixo e acima das médias. A escala térmica
# usa a mesma projeção vertical e deixa a escala em mm à esquerda.
min_temp, max_temp = min(maximas_medias) - 2, max(maximas_medias) + 2
marcas_temp = []
assert (min(maximas_medias), max(maximas_medias)) == (31.9, 33.5)
for grau in range(30, 36):
    y = 224 - 198 * (grau - min_temp) / (max_temp - min_temp)
    marcas_temp.append(f'<path d="M610 {y:.2f}h8"/><text x="623" y="{y+5:.2f}">{grau}</text>')
eixo_termico = (
    '<style>.painel .leg{position:relative}.painel .graf,.painel .eixo-termico{width:calc(100% - 50px)}'
    '.painel .eixo-termico{position:absolute;left:0;bottom:calc(100% + 6px);overflow:visible;pointer-events:none}'
    '.painel .eixo-termico text{fill:#fff;font:700 16px Inter}.painel .eixo-termico path{stroke:#ff8a80}'
    '.painel .graf circle+text{display:none}</style>'
    '<svg class="eixo-termico" viewBox="0 0 620 270" aria-hidden="true">'
    '<text x="25" y="14">mm</text><text x="623" y="14">°C</text>'
    + ''.join(marcas_temp) + '</svg>'
)
compacto = ('<style>body.cn .painel .n{font-size:76px}body.cn .painel .u{font-size:24px}'
            '.painel .itens div{font-size:38px}body.cn .painel .itens div{font-size:26px}</style>')

paineis += [
    {'ini': a2, 'fim': muda_rio, 'k': 'MAIOR MÁXIMA DO PAÍS · OEIRAS (PI)',
     'contador': contagem(42.9, '°C', em('f2', '42,9'), a2, VERMELHO, dec=1),
     'l': 'INMET, levantamento da Climatempo · 23/12 até 16h' + compacto},
    {'ini': muda_rio, 'fim': a3, 'k': 'RIO DE JANEIRO · NÍVEL DE CALOR',
     'contador': contagem(5, 'O MAIS ALTO DA ESCALA · 1ª VEZ', em('f2', '5'), muda_rio, VERMELHO),
     'l': 'g1 · quarta, 23/12<br>Aeroporto de Jacarepaguá: 41 °C às 12h (METAR)' + compacto},
    {'ini': a3, 'fim': a4, 'k': 'ENCHENTES · MATO GROSSO DO SUL',
     'contador': contagem(65, 'CIDADES ATINGIDAS', a3 + 1.1, a3),
     'itens': [{'t': em('f3', 'mil'), 'txt': 'Quase 1.000 pessoas fora de casa'},
               {'t': em('f3', 'duas'), 'txt': '2 vítimas'}],
     'l': 'Balanço até quarta, 23/12' + compacto},
    {'ini': a6, 'fim': a7, 'k': 'ALERTA LARANJA · TEMPESTADE',
     'contador': contagem(70, 'MUNICÍPIOS DO RS', em('f6', '70'), a6, LARANJA),
     'l': ('Até 12h de hoje · granizo e rajadas de 60 a 100 km/h<br>'
           'Amarelo de tempestade: 303 municípios no Sul e 139 no Norte') + compacto},
    {'ini': a7, 'fim': muda_calor, 'k': 'NATAL · ALERTA LARANJA DE CHUVA',
     'contador': contagem(200, 'MUNICÍPIOS DO RS', em('f7', '200'), a7, LARANJA),
     'l': ('Acumulado de 50 a 100 mm no dia · 25/12<br>'
           'Amarelo de tempestade em 1.157 municípios do Sul e Sudeste') + compacto},
    {'ini': muda_calor, 'fim': a8, 'k': 'ONDA DE CALOR · ALERTA VERMELHO',
     'itens': [{'t': muda_calor, 'txt': '2.257 municípios · 17 UFs'},
               {'t': em('f7', 'segunda-feira'), 'txt': 'Até 28/12 às 18h'}],
     'l': 'Temperatura 5 °C acima da média por mais de 5 dias' + compacto},
    {'ini': a8, 'fim': a9, 'k': 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(total7, 'MM SOMADOS EM 7 DIAS', em('f8', 'Domingo'), a8, dec=1),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a8+.20, 'dur': 1.6,
                 'linha': {'nome': 'Máximas médias (°C)' + eixo_termico,
                           'cor': VERMELHO, 'v': maximas_medias}},
     'itens': [] if CANTO else [
         {'t': em('f8', 'Domingo'), 'txt': 'Dom 27/12 · 146,9 mm somados'},
         {'t': em('f8', 'Norte'), 'txt': 'Capitais do Norte · 244,7 mm previstos'},
         {'t': muda_cuiaba, 'txt': 'Cuiabá · 41,3 °C previstos na sexta'},
     ],
     'l': 'Open-Meteo · todos os dias são previsão' + compacto},
    {'ini': a9, 'fim': a10, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(brasil, 'MM·ESTAÇÃO', em('f9', '4.361'), a9, dec=2),
     'ranking': {'itens': [{'nome': uf, 'v': int(v)} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a9+.3, 'dur': 1.0},
     'itens': [{'t': em('f9', '541'), 'txt': '27 capitais · 541 mm previstos em 7 dias'}],
     'l': ('CEMADEN · 753 pluviômetros · UFs em mm·estação<br>Previsão · Open-Meteo'
           '<style>.painel .rk .r .nm{flex:0 0 18%}body.cn .painel .n{font-size:63px}'
           'body:not(.cn) .painel .n{font-size:118px}</style>') + compacto},
    {'ini': a10, 'fim': a11, 'k': 'COMENTA AQUI',
     'itens': [{'t': em('f10', 'cidade'), 'txt': 'Como está o clima na sua cidade?'}],
     'l': compacto},
]

for p in paineis:
    c = p.get('contador')
    if c:
        assert p['ini'] <= c['ini'] < c['ini'] + c['dur'] < p['fim'], p['k']

fontes += [
    {'ini': a2, 'fim': muda_rio, 'html': '<b>Climatempo</b> · dados do INMET · 23/12'},
    {'ini': muda_rio, 'fim': a3, 'html': '<b>g1</b> · 23/12 | <b>NOAA · METAR</b> SBJR'},
    {'ini': a3, 'fim': a4, 'html': '<b>g1 MS</b> · 24/12 · balanço até 23/12'},
    {'ini': a6, 'fim': a7, 'html': '<b>INMET</b> · avisos 56830, 56828 e 56823 · 24/12'},
    {'ini': a7, 'fim': muda_calor, 'html': '<b>INMET</b> · avisos 56812 e 56811 · válidos em 25/12'},
    {'ini': muda_calor, 'fim': a8, 'html': '<b>INMET 56826</b> · válido até 28/12 às 18h'},
    {'ini': a8, 'fim': a9, 'html': '<b>Open-Meteo</b> · 24–30/12 · soma nas capitais'
                                  + ('<br>Dom 146,9 mm · Norte 244,7 mm · Cuiabá 41,3 °C' if CANTO else '')},
    {'ini': a9, 'fim': a10, 'html': '<b>CEMADEN</b> · soma por UF | <b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a10, 'fim': a11, 'html': f'CLIMA 24 H · {DATA}'},
]

cta = {'ini': a11, 'fim': DUR + .3, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}

ids_inmet = ', '.join(str(a['id']) for a in avisos_edicao)

cores = {**dict.fromkeys(('chuva', 'milimetros', 'milimetrosestacao', 'pluviometro', 'pluviometros', 'somados', 'enchentes', 'vitimas'), AZUL),
         **dict.fromkeys(('deteccoes', 'focos', 'tempestade', 'granizo', 'laranja', 'alerta'), LARANJA),
         **dict.fromkeys(('graus', 'calor', 'vermelho'), VERMELHO),
         **dict.fromkeys(('comenta', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'oeiras', 'piaui', 'rio', 'mato', 'grosso', 'grande', 'sul', 'santana', 'livramento',
           'gaucha', 'gauchos', 'atalaia', 'norte', 'amazonas', 'cuiaba'}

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
    'marca': 'INEMA · CLIMA 24 H', 'selo': 'INMET · NOAA · ' + DATA[:5],
    'camera': camera, 'sat': sat, 'estados': estados, 'imagens': imagens, 'pontos': pontos, 'pinos': pinos,
    'hero': hero, 'paineis': sorted(paineis, key=lambda p: p['ini']), 'cta': cta, 'fontes': sorted(fontes, key=lambda f: f['ini']), 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';')
print(f'cena.js · {DUR} s · {len(legenda)} blocos · IR {len(quadros)} quadros · '
      f'INMET {ids_inmet} · INPE/GOES-19 {deteccoes} · previsão {total7} mm')
