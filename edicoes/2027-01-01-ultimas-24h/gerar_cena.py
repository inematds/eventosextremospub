#!/usr/bin/env python3
"""Gera a cena vertical de 01/01/2027. --canto usa os tempos do avatar."""
import difflib, json, re, sys, unicodedata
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
DIA = '2027-01-01'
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


# Leituras isoladas sem confirmação (pesquisa/dados.md): fora da soma e do ar.
SUSPEITOS = {6635: 137.4, 3973: 269.17}  # Visconde do Rio Branco (MG) e Itajaí/Praia Brava (SC)
sensores = {}
soma = {}
for x in json.loads((B / 'cemaden_getJson2_todas_ufs.json').read_text()):
    try:
        t = datetime.strptime(x['datahoraUltimovalor'], '%d/%m/%y %H:%M').replace(tzinfo=timezone.utc)
        valor = float(x['acc24hr'])
    except (KeyError, ValueError, TypeError):
        continue
    if CORTE - timedelta(hours=6) < t <= CORTE and valor >= 0:
        if x['idestacao'] in SUSPEITOS:
            assert valor == SUSPEITOS[x['idestacao']]
            continue
        assert x['idestacao'] not in sensores
        sensores[x['idestacao']] = (x, t, valor)
        soma[x['uf']] = soma.get(x['uf'], 0) + valor

brasil = round(sum(soma.values()), 2)
ranking = sorted(((uf, round(v, 2)) for uf, v in soma.items()), key=lambda x: -x[1])[:3]

assert (brasil, len(sensores)) == (7257.32, 1065)
assert 3973 not in sensores
assert ranking == [
    ('SC', 1822.48), ('PR', 854.61), ('PA', 813.8),
]
assert R['cemaden']['soma_mm_estacoes'] == 7725.5  # inclui leituras fora da janela e as suspeitas

# RS desde 28/12: mais de 880 mil afetados (883.564 às 17h59 e 881.228 às 18h56), duas vítimas, 17 feridos (Defesa Civil estadual, 31/12).
# Vento de 134 km/h em Lajeado na quarta, 30/12 (MetSul). Pico de 1,2 milhão de clientes sem luz na noite de 30/12.
# Laguna (SC): tornado na noite de 30/12, confirmado pela Defesa Civil de SC em 31/12; cerca de 5 mil famílias (prefeitura).
# Alegrete: 1.216 fora de casa (Defesa Civil municipal, 31/12 às 12h). Detalhes em pesquisa/noticias.md.
# Coordenadas: centroides de geo/municipios.csv; Jacarepaguá é o aeroporto SBJR.
alegrete = (-55.7949, -29.7902)
quarai = (-56.4483, -30.384)
lajeado = (-51.9644, -29.4591)
porto_alegre = (-51.2065, -30.0318)
rs = (-53.3, -29.6)
cuiaba = (-56.0974, -15.601)
jacarepagua = (-43.37, -22.987)
laguna = (-48.7772, -28.4843)
guajara = (-65.3296, -10.7889)
teresina = (-42.8034, -5.09194)
chuva_ro = {c: max(v for x, _, v in sensores.values() if x['cidade'] == c) for c in ('GUAJARÁ-MIRIM', 'NOVA MAMORÉ')}
assert chuva_ro == {'GUAJARÁ-MIRIM': 84.6, 'NOVA MAMORÉ': 83.4}
assert 230 + 986 == 1216
assert R['noaa_metar']['tmax_top'][0][:2] == [41, 'SBJR']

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


vermelho = aviso('hoje', 'Onda de Calor', 'Grande Perigo', lambda a: vigente(a) and a['fim'] == '2027-01-02 23:59')
vermelho_norte = aviso('hoje', 'Onda de Calor', 'Grande Perigo', lambda a: vigente(a) and a['fim'] == '2027-01-05 23:59')
amarelo = aviso('hoje', 'Tempestade', 'Perigo Potencial', vigente)
avisos_edicao = (vermelho, vermelho_norte, amarelo)
assert [(a['id'], municipios(a)) for a in avisos_edicao] == [(56934, 1940), (56935, 24), (56942, 1435)]
assert len(set(filter(None, (vermelho['geocodes'] + ',' + vermelho_norte['geocodes']).split(',')))) == 1964
assert amarelo['fim'] == '2027-01-01 23:59'
assert all('5ºC acima da média' in a['riscos'][0] for a in (vermelho, vermelho_norte))
resumo_inmet = {a['id']: a['ufs'] for g in ('hoje', 'futuro') for a in R['inmet_avisos'][g]['avisos']}
assert len(resumo_inmet[amarelo['id']]) == 9
assert len(set(resumo_inmet[vermelho['id']]) | set(resumo_inmet[vermelho_norte['id']])) == 15  # 14 estados e o DF
assert any('40-60 km/h' in risco and 'granizo' in risco for risco in amarelo['riscos'])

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
assert dias[0]['tmax_pico'] == [38.3, 'Teresina']
for i, d in enumerate(dias):
    assert abs(sum(s['v'][i] for s in series) - d['soma_chuva_mm']) < .2
for s in series:
    assert abs(sum(s['v']) - regioes[s['nome']]) < .2
assert total7 == 1356.7
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2027-01-06', 243.4)
assert rotulos[0] == 'sex' and rotulos[5] == 'qua'
assert max(regioes, key=regioes.get) == 'N' and regioes['N'] == 420.6
maximas_medias = [d['tmax_media'] for d in dias]
assert max(d['tmax_pico'][0] for d in dias) == 38.3

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
assert len(capitais) == 27
for i, dia in enumerate(dias):
    assert abs(sum(c['daily']['precipitation_sum'][i] for c in capitais) - dia['soma_chuva_mm']) < .2

br = (-53.0, -14.0, 3.06)
sul = (-53.0, -28.6, 3.2)
calor = (-46.0, -17.0, 3.1)  # centro da área do aviso vermelho
muda_laguna = em('f1', 'Santa') - .15
muda_vento = em('f2', 'quarta')
muda_emerg = em('f3', 'Laguna') - .1
muda_quarai = em('f4', 'Quaraí')
muda_amarelo = em('f8', 'Alerta', 2)
muda_norte = em('f9', 'Norte')
muda_teresina = em('f9', 'Teresina')
tempestade = (-47.5, -23.0, 3.1)  # centro da área do aviso amarelo
vistas = {
    'f1': (sul[0], -18.0, 3.2) if CANTO else sul, 'f2': (*rs, 3.2), 'f3': (*porto_alegre, 3.24), 'f4': (*alegrete, 3.24),
    'f5': (*cuiaba, 3.2), 'f6': (*jacarepagua, 3.22), 'f7': (-61.5, guajara[1], 3.18), 'f8': calor, 'f9': (-54.0, -9.0, 3.13),
    'f10': (-50.0, -18.0, 3.06), 'f11': br, 'f12': br,
}
mudancas = {
    'f1': [(muda_laguna, (-51.0, -18.0 if CANTO else laguna[1], 3.2))],
    'f2': [(muda_vento, (*lajeado, 3.24))],
    'f3': [(muda_emerg, (-50.5, laguna[1], 3.24))],
    'f8': [(muda_amarelo, tempestade)],
    'f9': [(muda_teresina, (*teresina, 3.16))],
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
ausentes_ir = {datetime.fromisoformat('2026-12-31T19:30:00+00:00')}
assert len(datas_ir) == 48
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


a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12 = [ini(f'f{i}') for i in range(2, 13)]
estados = [
    estado('rs-abre', ['RS'], 0, a4, [251, 146, 60], .30),
    estado('sc-abre', ['SC'], muda_laguna, a2, [255, 42, 31], .30),
    estado('sc-emergencia', ['SC'], muda_emerg, a4, [251, 146, 60], .30),
    estado('cheia-rs', ['RS'], a4, a5, [60, 150, 255]),
    estado('chuva-mt', ['MT'], a5, a6, [60, 150, 255]),
    estado('calor-rj', ['RJ'], a6, a7, [255, 42, 31], .34),
    estado('chuva-ro', ['RO'], a7, a8, [60, 150, 255]),
    estado('norte-previsto', ['AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO'],
           muda_norte, muda_teresina, [45, 212, 191], .30),
    estado('pi-previsto', ['PI'], muda_teresina, a10, [255, 42, 31], .30),
    estado('maiores-somas', [uf for uf, _ in ranking], a10, a11, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60), 'Grande Perigo': (255, 42, 31)}
alfa_aviso = {'Perigo Potencial': .5, 'Perigo': .82, 'Grande Perigo': .46}
for a, inicio, fim_aviso in [(vermelho, a8, muda_amarelo), (vermelho_norte, a8, muda_amarelo), (amarelo, muda_amarelo, a9)]:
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
    pin('Lajeado (RS)', '134 km/h na quarta, 30/12', *lajeado, muda_vento+.35, a3-.12, h=25),
    pin('Laguna (SC)', 'Tornado na quarta, 30/12', *laguna, muda_laguna+.35, a2-.12, h=25),
    pin('Laguna (SC)', 'Situação de emergência', *laguna, muda_emerg+.35, a4-.12, h=25),
    pin('Porto Alegre (RS)', 'Situação de emergência', *porto_alegre, a3+.42, muda_emerg-.12, h=25),
    pin('Alegrete (RS)', 'Rio Ibirapuitã · 13,03 m', *alegrete, a4+.42, muda_quarai-.12, h=25),
    pin('Quaraí (RS)', 'Mais de 1.100 fora de casa', *quarai, muda_quarai+.1, a5-.12, h=25),
    pin('Cuiabá (MT)', 'Temporal na véspera da virada', *cuiaba, a5+.42, a6-.12, h=25),
    pin('Rio de Janeiro (RJ)', 'Aeroporto de Jacarepaguá', *jacarepagua, a6+.42, a7-.12, h=25),
    pin('Guajará-Mirim (RO)', '84,6 mm em 24 horas', *guajara, a7+.42, a8-.12, h=25),
    pin('Teresina (PI)', '38,3 °C previstos hoje', *teresina, muda_teresina+.35, a10-.12, h=25),
]
paineis = []
fontes = [
    {'ini': 0, 'fim': a2, 'html': '<b>Defesa Civil do RS</b> · 31/12 | <b>Defesa Civil de SC</b> · 31/12'},
]

pontos = []

hero = [{
    'ini': 0, 'fim': a2,
    'html': f'<div class="t1" style="font-size:116px;margin-bottom:12px">{DATA}</div>'
            '<div class="t3" style="font-size:66px;margin-top:0;color:#5ec8ff">+ DE 880 MIL AFETADOS</div>'
            '<div class="t4" style="font-size:38px">TEMPORAIS NO RIO GRANDE DO SUL</div>'
            '<div class="t4" style="margin-top:18px;font-size:38px;color:#fb923c">TORNADO CONFIRMADO EM LAGUNA (SC)</div>',
}]

# A linha do motor reserva 2 °C abaixo e acima das médias. A escala térmica
# usa a mesma projeção vertical e deixa a escala em mm à esquerda.
min_temp, max_temp = min(maximas_medias) - 2, max(maximas_medias) + 2
marcas_temp = []
assert (min(maximas_medias), max(maximas_medias)) == (30.2, 31.5)
for grau in range(29, 34):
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
    # Texto até o número entrar: o contador ficaria em 0 por vários segundos.
    {'ini': a2, 'fim': muda_vento, 'k': 'TEMPORAIS NO RS · DESDE 28/12',
     'itens': [{'t': a2, 'txt': 'Mais de 880 mil pessoas afetadas'},
               {'t': em('f2', 'duas'), 'txt': 'Duas vítimas · 17 feridos'}],
     'l': 'Balanço preliminar · 31/12' + compacto},
    {'ini': muda_vento, 'fim': a3, 'k': 'VENDAVAL · QUARTA, 30/12',
     'contador': contagem(134, 'KM/H EM LAJEADO (RS)', em('f2', '134') + .3, muda_vento, LARANJA),
     'itens': [{'t': em('f2', 'quilômetros'), 'txt': 'Pico: 1,2 milhão de clientes sem luz'}],
     'l': 'Vento à tarde · falta de luz à noite' + compacto},
    {'ini': a3, 'fim': muda_emerg, 'k': 'EMERGÊNCIA · PORTO ALEGRE (RS)',
     'itens': [{'t': a3, 'txt': 'Mais de 500 árvores caídas'}],
     'l': 'Decreto da prefeitura · 31/12' + compacto},
    {'ini': muda_emerg, 'fim': a4, 'k': 'EMERGÊNCIA · LAGUNA (SC)',
     'contador': contagem(5, 'MIL FAMÍLIAS · ESTIMATIVA', em('f3', '5') + .3, max(muda_emerg, em('f3', 'cerca') - .3), LARANJA),
     'itens': [{'t': em('f3', 'Catarina'), 'txt': 'Tornado e microexplosões · 53 postes caídos'}],
     'l': 'Balanço preliminar da prefeitura · 31/12' + compacto},
    {'ini': a4, 'fim': a5, 'k': 'ENCHENTE · FRONTEIRA OESTE DO RS',
     'contador': contagem(1216, 'FORA DE CASA EM ALEGRETE', em('f4', '1.216') + .6, a4),
     'itens': [{'t': em('f4', 'enchente'), 'txt': 'Rio 3,33 m acima da cota de inundação'},
               {'t': muda_quarai, 'txt': 'Quaraí: mais de 1.100 pessoas'}],
     'l': 'Alegrete às 12h · Quaraí às 8h · 31/12' + compacto},
    {'ini': a5, 'fim': a6, 'k': 'TEMPORAL · CUIABÁ (MT)',
     'itens': [{'t': em('f5', 'avenidas'), 'txt': 'Avenida da Prainha alagada'},
               {'t': em('f5', 'tendas'), 'txt': 'Tendas arrancadas no Parque das Águas'}],
     'l': 'Tarde de 31/12 · também em Várzea Grande' + compacto},
    {'ini': a6, 'fim': a7, 'k': 'CALOR · RIO DE JANEIRO',
     'contador': contagem(41, '°C · JACAREPAGUÁ', em('f6', '41'), a6, VERMELHO),
     'itens': [{'t': em('f6', 'graus'), 'txt': 'Galeão e Campo dos Afonsos: 40 °C'}],
     'l': 'Medida do aeroporto · 31/12 às 12h e às 15h' + compacto},
    {'ini': a7, 'fim': a8, 'k': 'CHUVA FORTE · RONDÔNIA',
     'contador': contagem(84.6, 'MM EM 24 HORAS', em('f7', '84') + .3, a7, dec=1),
     'itens': [{'t': em('f7', 'chuva'), 'txt': 'Nova Mamoré, cidade vizinha: 83,4 mm'}],
     'l': 'Guajará-Mirim · pluviômetro do CEMADEN' + compacto},
    {'ini': a8, 'fim': muda_amarelo, 'k': 'ONDA DE CALOR · ALERTA VERMELHO',
     'contador': contagem(1964, 'MUNICÍPIOS · 14 ESTADOS E O DF', em('f8', '1.964'), a8, VERMELHO),
     'itens': [{'t': em('f8', 'municípios'), 'txt': '1.940 até 02/01 · 24 no Norte até 05/01'}],
     'l': 'Temperatura 5 °C acima da média por mais de 5 dias' + compacto},
    {'ini': muda_amarelo, 'fim': a9, 'k': 'TEMPESTADE · ALERTA AMARELO',
     'contador': contagem(1435, 'MUNICÍPIOS · 9 ESTADOS', em('f8', 'tempestade'), muda_amarelo, AMARELO),
     'itens': [{'t': em('f8', 'tempestade'), 'txt': 'Granizo e vento de 40 a 60 km/h'}],
     'l': 'Até hoje, 01/01, às 23h59' + compacto},
    {'ini': a9, 'fim': a10, 'k': 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(total7, 'MM SOMADOS EM 7 DIAS', em('f9', 'chuvoso'), a9, dec=1),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a9+.20, 'dur': 1.6,
                 'linha': {'nome': 'Máximas médias (°C)' + eixo_termico,
                           'cor': VERMELHO, 'v': maximas_medias}},
     'itens': [] if CANTO else [
         {'t': em('f9', 'chuvoso'), 'txt': 'Quarta, 06/01 · 243,4 mm somados'},
         {'t': muda_norte, 'txt': 'Capitais do Norte · 420,6 mm previstos'},
         {'t': muda_teresina, 'txt': 'Teresina · 38,3 °C previstos hoje'},
     ],
     'l': 'Open-Meteo · todos os dias são previsão' + compacto},
    {'ini': a10, 'fim': a11, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(brasil, 'MM·ESTAÇÃO', em('f10', '7.200'), a10, dec=2),
     'ranking': {'itens': [{'nome': uf, 'v': int(v)} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a10+.3, 'dur': 1.0},
     'itens': [{'t': em('f10', '1.350'), 'txt': '27 capitais · 1.356,7 mm previstos em 7 dias'}],
     'l': ('CEMADEN · 1.065 pluviômetros · UFs em mm·estação<br>Previsão · Open-Meteo'
           '<style>.painel .rk .r .nm{flex:0 0 18%}body.cn .painel .n{font-size:63px}'
           'body:not(.cn) .painel .n{font-size:118px}</style>') + compacto},
    {'ini': a11, 'fim': a12, 'k': 'COMENTA AQUI',
     'itens': [{'t': em('f11', 'cidade'), 'txt': 'Como está o clima na sua cidade?'}],
     'l': compacto},
]

for p in paineis:
    c = p.get('contador')
    if c:
        assert p['ini'] <= c['ini'] < c['ini'] + c['dur'] < p['fim'], p['k']

fontes += [
    {'ini': a2, 'fim': a3, 'html': '<b>Defesa Civil do RS</b> · 31/12 | <b>MetSul</b> · 30/12'},
    {'ini': a3, 'fim': a4, 'html': '<b>Prefeituras</b> de Porto Alegre e Laguna · ND Mais · 31/12'},
    {'ini': a4, 'fim': a5, 'html': '<b>Defesa Civil de Alegrete</b> · Alegrete Tudo · 31/12'},
    {'ini': a5, 'fim': a6, 'html': '<b>24 Horas MT</b> · Estadão Mato Grosso · 31/12'},
    {'ini': a6, 'fim': a7, 'html': '<b>METAR/NOAA</b> · aeroportos · 31/12'},
    {'ini': a7, 'fim': a8, 'html': '<b>CEMADEN</b> · 24 h até 01/01 às 5h10'},
    {'ini': a8, 'fim': muda_amarelo, 'html': '<b>INMET 56934 e 56935</b> · vigentes em 01/01'},
    {'ini': muda_amarelo, 'fim': a9, 'html': '<b>INMET 56942</b> · válido até hoje, 01/01'},
    {'ini': a9, 'fim': a10, 'html': '<b>Open-Meteo</b> · 01/01 a 07/01 · soma nas capitais'
                                   + ('<br>Quarta 243,4 mm · Norte 420,6 mm · Teresina 38,3 °C' if CANTO else '')},
    {'ini': a10, 'fim': a11, 'html': '<b>CEMADEN</b> · soma por UF | <b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a11, 'fim': a12, 'html': f'CLIMA 24 H · {DATA}'},
]

cta = {'ini': a12, 'fim': DUR + .3, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}

ids_inmet = ', '.join(str(a['id']) for a in avisos_edicao)

cores = {**dict.fromkeys(('chuva', 'milimetros', 'milimetrosestacao', 'pluviometro', 'pluviometros', 'somados', 'chuvoso', 'agua', 'centimetros', 'transbordaram', 'metros'), AZUL),
         **dict.fromkeys(('enchente', 'enchentes', 'inundacao', 'ocorrencias', 'vitimas', 'fogo', 'deteccoes', 'emergencia', 'feridos', 'luz', 'arvores', 'laranja', 'vento', 'rajada', 'granizo', 'ciclone', 'tempestade', 'temporais', 'alerta', 'tornado', 'atingidas'), LARANJA),
         **dict.fromkeys(('graus', 'calor', 'quente', 'recorde', 'vermelho'), VERMELHO),
         **dict.fromkeys(('comenta', 'amarelo', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'rio', 'grande', 'sul', 'porto', 'alegre', 'alegrete', 'quarai', 'cuiaba', 'jacarepagua', 'laguna', 'lajeado', 'santa', 'catarina', 'rondonia', 'guajaramirim', 'norte', 'teresina'}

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
      f'INMET {ids_inmet} · previsão {total7} mm')
