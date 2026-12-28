#!/usr/bin/env python3
"""Gera a cena vertical de 28/12/2026. --canto usa os tempos do avatar."""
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
DIA = '2026-12-28'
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

assert (brasil, len(sensores)) == (9436.5, 1343)
assert ranking == [
    ('SP', 3519.55), ('PR', 1135.57), ('SC', 899.7),
]
assert R['cemaden']['soma_mm_estacoes'] == 9870.4  # inclui leituras posteriores ao corte

# Ituporanga: 50 cm de água numa casa, três idosas retiradas (Corpo de Bombeiros Militar de SC, 27/12).
# Taió: 92,11 mm em 24 h (CEMADEN, Margem Esquerda). Campinas: 50 ocorrências e 8 imóveis alagados (Defesa Civil, via g1).
# Alegrete: rio Ibirapuitã a 11,71 m às 18h, cota 9,70 m; 49 desabrigados e 85 desalojados (Defesa Civil de Alegrete, 27/12).
# MS: 43 dos 79 municípios com decreto e mais de 400 resgatados (governo do estado, balanço de 26/12).
# Detalhes em pesquisa/noticias.md. Coordenadas: centroides de geo/municipios.csv.
ituporanga = (-49.5963, -27.4101)
taio = (-49.9942, -27.121)
campinas = (-47.0659, -22.9053)
alegrete = (-55.7949, -29.7902)
ms = (-54.8, -20.6)
teresina = (-42.8034, -5.0919)
taio_mm, = [v for x, _, v in sensores.values() if x['cidade'] == 'TAIÓ']
agrolandia_mm, = [v for x, _, v in sensores.values() if x['cidade'] == 'AGROLÂNDIA']
assert (taio_mm, agrolandia_mm) == (92.11, 87.2)
assert 49 + 85 == 134

avisos = json.loads((B / 'inmet_avisos_ativos.json').read_text())
corte_local = CORTE.astimezone(BRT).strftime('%Y-%m-%d %H:%M')


def aviso(grupo, tipo, severidade, valido):
    item, = [a for a in avisos[grupo] if a['descricao'] == tipo
             and a['severidade'] == severidade and not a['encerrado'] and valido(a)]
    return item


def vigente(a):
    return a['inicio'] <= corte_local < a['fim']


def municipios(item):
    return len(set(filter(None, item['geocodes'].split(','))))


vermelho = aviso('hoje', 'Onda de Calor', 'Grande Perigo', vigente)
amarelo_sul = aviso('hoje', 'Tempestade', 'Perigo Potencial', vigente)
avisos_edicao = (vermelho, amarelo_sul)
assert [(a['id'], municipios(a)) for a in avisos_edicao] == [(56876, 1940), (56887, 1245)]
assert vermelho['fim'] == amarelo_sul['fim'] == '2026-12-29 23:59'
assert datetime.fromisoformat(vermelho['fim']).weekday() == 1  # terça-feira
assert any('5ºC acima da média' in risco for risco in vermelho['riscos'])
resumo_inmet = {a['id']: a['ufs'] for g in ('hoje', 'futuro') for a in R['inmet_avisos'][g]['avisos']}
assert resumo_inmet[amarelo_sul['id']] == {'PR': 398, 'SC': 295, 'RS': 497, 'MS': 20, 'SP': 35}
assert len(resumo_inmet[vermelho['id']]) == 11  # 10 estados e o DF
assert any('40-60 km/h' in risco and 'granizo' in risco for risco in amarelo_sul['riscos'])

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
assert (deteccoes, para) == (1239, 770)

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
assert dias[0]['tmax_pico'] == [38.0, 'Teresina']
for i, d in enumerate(dias):
    assert abs(sum(s['v'][i] for s in series) - d['soma_chuva_mm']) < .2
for s in series:
    assert abs(sum(s['v']) - regioes[s['nome']]) < .2
assert total7 == 708.0
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2027-01-02', 142.8)
assert rotulos[0] == 'seg' and rotulos[2] == 'qua' and rotulos[5] == 'sáb'
assert max(regioes, key=regioes.get) == 'N' and regioes['N'] == 308.1
maximas_medias = [d['tmax_media'] for d in dias]
assert max(d['tmax_pico'][0] for d in dias) == 39.6
assert dias[2]['tmax_pico'] == [39.6, 'Teresina']  # quarta

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
assert len(capitais) == 27
for i, dia in enumerate(dias):
    assert abs(sum(c['daily']['precipitation_sum'][i] for c in capitais) - dia['soma_chuva_mm']) < .2

br = (-53.0, -14.0, 3.06)
sul = (-52.5, -27.8, 3.15)
calor = (-46.0, -17.0, 3.1)  # centro da área do aviso vermelho
muda_sp = em('f1', 'Campinas')
muda_rs = em('f1', 'No')
muda_sul = em('f7', 'No')
muda_norte = em('f8', 'Norte')
muda_teresina = em('f8', 'Teresina')
vistas = {
    'f1': (*ituporanga, 3.2), 'f2': (*ituporanga, 3.24), 'f3': (*taio, 3.24), 'f4': (*campinas, 3.24),
    'f5': (*alegrete, 3.24), 'f6': (*ms, 3.15), 'f7': calor, 'f8': (-54.0, -9.0, 3.13),
    'f9': (-51.0, -21.0, 3.06), 'f10': br, 'f11': br,
}
mudancas = {
    'f1': [(muda_rs, (*alegrete, 3.2))],  # Campinas fica 0,7 s na fala: sem parada própria da câmera
    'f7': [(muda_sul, sul)],
    'f8': [(muda_teresina, (-43.5, -8.0, 3.16))],  # abaixo do limite norte do recorte GOES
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
ausentes_ir = set()
assert len(datas_ir) == 49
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
    estado('agua-sc-abre', ['SC'], 0, a2, [60, 150, 255]),
    estado('agua-sp-abre', ['SP'], muda_sp, a2, [60, 150, 255]),
    estado('cheia-rs-abre', ['RS'], muda_rs, a2, [60, 150, 255]),
    estado('agua-sc', ['SC'], a2, a4, [60, 150, 255]),
    estado('agua-sp', ['SP'], a4, a5, [60, 150, 255]),
    estado('cheia-rs', ['RS'], a5, a6, [60, 150, 255]),
    estado('enchentes-ms', ['MS'], a6, a7, [251, 146, 60], .34),
    estado('norte-previsto', ['AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO'],
           muda_norte, muda_teresina, [45, 212, 191], .30),
    estado('teresina-prevista', ['PI'], muda_teresina, a9, [255, 42, 31], .25),
    estado('maiores-somas', [uf for uf, _ in ranking], a9, a10, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60), 'Grande Perigo': (255, 42, 31)}
alfa_aviso = {'Perigo Potencial': .5, 'Perigo': .82, 'Grande Perigo': .46}
for a, inicio, fim_aviso in [(vermelho, a7, muda_sul), (amarelo_sul, muda_sul, a8)]:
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
    pin('Ituporanga (SC)', 'Casas alagadas', *ituporanga, .3, muda_rs-.12, h=25),
    pin('Alegrete (RS)', 'Enchente do rio Ibirapuitã', *alegrete, muda_rs+.35, a2-.12, h=25),
    pin('Ituporanga (SC)', 'Temporal de domingo', *ituporanga, a2+.42, a3-.12, h=25),
    pin('Taió (SC)', 'Alto Vale do Itajaí', *taio, a3+.42, a4-.12, h=25),
    pin('Campinas (SP)', 'Temporal de domingo', *campinas, a4+.42, a5-.12, h=25),
    pin('Alegrete (RS)', 'Rio Ibirapuitã', *alegrete, a5+.42, a6-.12, h=25),
    pin('Teresina (PI)', 'Pico de calor previsto', *teresina, muda_teresina+.45, a9-.12, h=25),
]
paineis = []
fontes = [
    {'ini': 0, 'fim': a2, 'html': '<b>CEMADEN</b> · <b>Bombeiros SC</b> · <b>g1</b> · <b>Defesa Civil de Alegrete</b> · 27/12'},
]

# Os focos do INPE ficaram fora do roteiro de hoje (pauta: enchentes e calor); a contagem segue conferida acima.
pontos = []

hero = [{
    'ini': 0, 'fim': a2,
    'html': f'<div class="t1" style="font-size:116px;margin-bottom:12px">{DATA}</div>'
            '<div class="t3" style="font-size:66px;margin-top:0;color:#5ec8ff">A ÁGUA INVADIU CASAS</div>'
            '<div class="t4" style="font-size:38px">92 MM EM 24 H EM TAIÓ (SC)</div>'
            '<div class="t4" style="margin-top:18px;font-size:38px;color:#ff2a1f">ENCHENTE NO RS · 134 FORA DE CASA</div>',
}]

# A linha do motor reserva 2 °C abaixo e acima das médias. A escala térmica
# usa a mesma projeção vertical e deixa a escala em mm à esquerda.
min_temp, max_temp = min(maximas_medias) - 2, max(maximas_medias) + 2
marcas_temp = []
assert (min(maximas_medias), max(maximas_medias)) == (30.7, 33.0)
for grau in range(29, 36):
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
    {'ini': a2, 'fim': a3, 'k': 'ENXURRADA · ITUPORANGA (SC)',
     'contador': contagem(50, 'CM DE ÁGUA DENTRO DE CASA', em('f2', '50'), a2),
     'itens': [{'t': em('f2', 'retiraram'), 'txt': 'Três idosas retiradas'}],
     'l': 'Corpo de Bombeiros Militar · tarde de 27/12' + compacto},
    {'ini': a3, 'fim': a4, 'k': 'CHUVA FORTE · TAIÓ (SC)',
     'contador': contagem(92, 'MM EM 24 HORAS', em('f3', '92'), a3),
     'itens': [{'t': em('f3', 'Agrolândia'), 'txt': 'Agrolândia · 87 mm'}],
     'l': 'Pluviômetros do Alto Vale do Itajaí' + compacto},
    {'ini': a4, 'fim': a5, 'k': 'TEMPORAL · CAMPINAS (SP)',
     'contador': contagem(50, 'OCORRÊNCIAS', em('f4', '50'), a4, LARANJA),
     'itens': [{'t': em('f4', '8'), 'txt': '8 imóveis alagados'}],
     'l': 'Balanço da Defesa Civil · domingo, 27/12' + compacto},
    {'ini': a5, 'fim': a6, 'k': 'ENCHENTE · RIO IBIRAPUITÃ (RS)',
     'contador': contagem(11.71, 'METROS', em('f5', '11,71'), a5, dec=2),
     'itens': [{'t': em('f5', 'dois'), 'txt': 'Cota de inundação: 9,70 m'},
               {'t': em('f5', 'cota'), 'txt': '85 desalojados · 49 desabrigados'}],
     'l': 'Alegrete · boletim das 18h de 27/12' + compacto},
    {'ini': a6, 'fim': a7, 'k': 'ENCHENTES · MATO GROSSO DO SUL',
     'contador': contagem(43, 'DE 79 CIDADES SOB DECRETO', em('f6', '43'), a6, LARANJA),
     'itens': [{'t': em('f6', '400'), 'txt': 'Mais de 400 pessoas resgatadas'}],
     'l': 'Desde o início da operação · balanço de 26/12' + compacto},
    {'ini': a7, 'fim': muda_sul, 'k': 'ONDA DE CALOR · ALERTA VERMELHO',
     'contador': contagem(1940, 'MUNICÍPIOS · 10 ESTADOS E O DF', em('f7', '1.940'), a7, VERMELHO),
     'itens': [{'t': em('f7', 'terça-feira'), 'txt': 'Até terça, 29/12, às 23h59'}],
     'l': 'Temperatura 5 °C acima da média por mais de 5 dias' + compacto},
    {'ini': muda_sul, 'fim': a8, 'k': 'TEMPESTADE · ALERTA AMARELO',
     'contador': contagem(1245, 'MUNICÍPIOS', em('f7', 'tempestade'), muda_sul, AMARELO),
     'itens': [{'t': em('f7', 'amarelo'), 'txt': 'RS 497 · PR 398 · SC 295 · SP 35 · MS 20'}],
     'l': 'Até terça, 29/12 · granizo e ventos de 40 a 60 km/h' + compacto},
    {'ini': a8, 'fim': a9, 'k': 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(total7, 'MM SOMADOS EM 7 DIAS', em('f8', 'chuvoso'), a8, dec=1),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a8+.20, 'dur': 1.6,
                 'linha': {'nome': 'Máximas médias (°C)' + eixo_termico,
                           'cor': VERMELHO, 'v': maximas_medias}},
     'itens': [] if CANTO else [
         {'t': em('f8', 'chuvoso'), 'txt': 'Sábado, 02/01 · 142,8 mm somados'},
         {'t': muda_norte, 'txt': 'Capitais do Norte · 308,1 mm previstos'},
         {'t': muda_teresina, 'txt': 'Teresina · 39,6 °C previstos na quarta'},
     ],
     'l': 'Open-Meteo · todos os dias são previsão' + compacto},
    {'ini': a9, 'fim': a10, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(brasil, 'MM·ESTAÇÃO', em('f9', '9.430'), a9, dec=2),
     'ranking': {'itens': [{'nome': uf, 'v': int(v)} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a9+.3, 'dur': 1.0},
     'itens': [{'t': em('f9', '708'), 'txt': '27 capitais · 708 mm previstos em 7 dias'}],
     'l': ('CEMADEN · 1.343 pluviômetros · UFs em mm·estação<br>Previsão · Open-Meteo'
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
    {'ini': a2, 'fim': a3, 'html': '<b>Corpo de Bombeiros Militar de SC</b> · 27/12'},
    {'ini': a3, 'fim': a4, 'html': '<b>CEMADEN</b> · 27/12 às 5h30 a 28/12 às 5h30'},
    {'ini': a4, 'fim': a5, 'html': '<b>Defesa Civil de Campinas</b> · g1 · 27/12'},
    {'ini': a5, 'fim': a6, 'html': '<b>Defesa Civil de Alegrete</b> · 27/12 às 18h'},
    {'ini': a6, 'fim': a7, 'html': '<b>Governo de Mato Grosso do Sul</b> · 26/12'},
    {'ini': a7, 'fim': muda_sul, 'html': '<b>INMET 56876</b> · válido até 29/12'},
    {'ini': muda_sul, 'fim': a8, 'html': '<b>INMET 56887</b> · válido até 29/12'},
    {'ini': a8, 'fim': a9, 'html': '<b>Open-Meteo</b> · 28/12 a 03/01 · soma nas capitais'
                                  + ('<br>Sábado 142,8 mm · Norte 308,1 mm · Teresina 39,6 °C' if CANTO else '')},
    {'ini': a9, 'fim': a10, 'html': '<b>CEMADEN</b> · soma por UF | <b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a10, 'fim': a11, 'html': f'CLIMA 24 H · {DATA}'},
]

cta = {'ini': a11, 'fim': DUR + .3, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}

ids_inmet = ', '.join(str(a['id']) for a in avisos_edicao)

cores = {**dict.fromkeys(('chuva', 'milimetros', 'milimetrosestacao', 'pluviometro', 'pluviometros', 'somados', 'chuvoso', 'agua', 'centimetros', 'transbordaram', 'metros'), AZUL),
         **dict.fromkeys(('enchente', 'enchentes', 'inundacao', 'ocorrencias', 'resgatadas', 'decreto', 'tempestade', 'granizo', 'alerta'), LARANJA),
         **dict.fromkeys(('graus', 'calor', 'quente', 'vermelho'), VERMELHO),
         **dict.fromkeys(('comenta', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'santa', 'catarina', 'rio', 'grande', 'sul', 'campinas', 'ituporanga', 'taio', 'agrolandia', 'alegrete', 'mato', 'grosso',
           'norte', 'teresina'}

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
    'marca': 'INEMA · CLIMA 24 H', 'selo': 'INMET · CEMADEN · ' + DATA[:5],
    'camera': camera, 'sat': sat, 'estados': estados, 'imagens': imagens, 'pontos': pontos, 'pinos': pinos,
    'hero': hero, 'paineis': sorted(paineis, key=lambda p: p['ini']), 'cta': cta, 'fontes': sorted(fontes, key=lambda f: f['ini']), 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';')
print(f'cena.js · {DUR} s · {len(legenda)} blocos · IR {len(quadros)} quadros · '
      f'INMET {ids_inmet} · INPE/GOES-19 {deteccoes} · previsão {total7} mm')
