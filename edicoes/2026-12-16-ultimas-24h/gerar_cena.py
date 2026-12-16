#!/usr/bin/env python3
"""Gera a cena vertical de 16/12/2026. --canto usa os tempos do avatar."""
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
DIA = '2026-12-16'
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

assert (brasil, len(sensores)) == (9996.72, 1286)
assert [(uf, round(v, 2)) for uf, v in ranking] == [('SP', 3206.55), ('PR', 1462.58), ('MG', 1402.36)]
assert R['cemaden']['soma_mm_estacoes'] == 10418.6  # Inclui leituras recebidas após o corte.
locais = {
    # Coordenadas municipais em geo/municipios.csv.
    'f5': ('Ji-Paraná', -61.9322, -10.8777, 17355, 126.6, '126,6'),
    'f6': ('Entre-Ijuís', -54.2686, -28.3686, 7334, 42.8, '42,8'),
}
for cidade, _, _, sensor, valor, _ in locais.values():
    x, _, v = sensores[sensor]
    assert cidade.upper() == x['cidade'] and v == valor

campo_grande = (-54.6295, -20.4486)
sao_paulo = (-46.6395, -23.5329)
rio = (-43.1964, -22.9129)
emergencias_ms = 22  # Governo de MS e Diário Oficial de 15/12 · pesquisa/noticias.md
vitimas_sp = 2  # Balanço da Defesa Civil paulista publicado em 15/12 · pesquisa/noticias.md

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


def comeca_ao_meio_dia(a):
    return a['inicio'] == f'{DIA} 12:00'


amarelo = aviso('hoje', 'Tempestade', 'Perigo Potencial', vigente)
laranja = aviso('hoje', 'Tempestade', 'Perigo', vigente)
laranja_tarde = aviso('hoje', 'Tempestade', 'Perigo', comeca_ao_meio_dia)
calor = aviso('hoje', 'Onda de Calor', 'Grande Perigo', vigente)
umidade = aviso('hoje', 'Baixa Umidade', 'Perigo Potencial', vigente)
amarelo_amanha = aviso('futuro', 'Tempestade', 'Perigo Potencial', comeca_amanha)


def municipios(item):
    return len(set(filter(None, item['geocodes'].split(','))))


assert [(a['id'], municipios(a)) for a in (amarelo, laranja, laranja_tarde, calor, umidade, amarelo_amanha)] == [
    (56716, 2121), (56723, 215), (56722, 1172), (56700, 147), (56715, 510), (56718, 2477),
]
assert set(laranja['estados'].split(',')) == {
    'Mato Grosso do Sul', 'São Paulo', 'Mato Grosso', 'Paraná', 'Goiás', 'Minas Gerais'
}
assert set(laranja_tarde['estados'].split(',')) == {
    'Paraná', 'Minas Gerais', 'São Paulo', 'Espírito Santo', 'Rio de Janeiro', 'Goiás', 'Mato Grosso do Sul'
}
assert set(calor['estados'].split(',')) == {'Bahia', 'Tocantins', 'Piauí', 'Minas Gerais', 'Goiás'}
assert all(a['fim'] == f'{DIA} 23:59' for a in (amarelo, laranja, laranja_tarde, calor))
assert umidade['fim'] == f'{DIA} 22:00' and amarelo_amanha['fim'] == f'{amanha} 23:59'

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
assert (deteccoes, maranhao) == (4172, 1575)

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
assert total7 == 821.5
assert abs(sum(regioes.values()) - total7) < .2
assert abs(sum(d['soma_chuva_mm'] for d in dias) - total7) < .2
pico_chuva = max(dias, key=lambda d: d['soma_chuva_mm'])
assert (pico_chuva['dia'], pico_chuva['soma_chuva_mm']) == ('2026-12-19', 148.2)
assert max(regioes, key=regioes.get) == 'N' and regioes['N'] == 250.5
maximas_medias = [d['tmax_media'] for d in dias]
pico_calor = max(dias, key=lambda d: d['tmax_pico'][0])
assert pico_calor['dia'] == DIA and pico_calor['tmax_pico'] == [39.8, 'Teresina']

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
assert len(capitais) == 27
for i, dia in enumerate(dias):
    assert abs(sum(c['daily']['precipitation_sum'][i] for c in capitais) - dia['soma_chuva_mm']) < .2

previsao_rio = [d for d in R['openmeteo_capitais']['linhas'] if d['cap'] == 'Rio de Janeiro']
assert [d['dia'] for d in previsao_rio[:2]] == [DIA, amanha]
assert [d['chuva'] for d in previsao_rio[:2]] == [7, 28.6]

br = (-53.5, -14.0, 3.05)
muda_brasil = em('f4', 'Brasil')
muda_calor = em('f7', 'Onda')
vistas = {
    'f1': (-56, -15, 3.13), 'f2': (*campo_grande, 3.5), 'f3': (*sao_paulo, 3.55),
    'f4': (-45, -6, 3.28), 'f7': (-50, -20, 3.08), 'f8': (*rio, 3.50),
    'f9': (-51.5, -8.5, 3.06), 'f10': (-49, -19, 3.12), 'f11': br, 'f12': br,
}
for fid, (_, lon, lat, *_) in locais.items():
    vistas[fid] = (lon, lat, 3.55)
mudancas = {
    'f4': (muda_brasil, br),
    'f7': (muda_calor, (-45, -13, 3.26)),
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
datas_ir = [datetime.fromisoformat(h) for h in horas]
assert len(datas_ir) == 48 and datas_ir[0].isoformat() == '2026-12-15T08:00:00+00:00'
assert datas_ir[-1].isoformat() == '2026-12-16T07:30:00+00:00'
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


a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12 = (ini(f'f{i}') for i in range(2, 13))

estados = [
    estado('abertura', ['RO', 'MS'], -.7, a2, [60, 150, 255], .37),
    estado('emergencia-ms', ['MS'], a2, a3, [251, 146, 60], .32),
    estado('enxurradas-sp', ['SP'], a3, a4, [60, 150, 255]),
    estado('focos-ma', ['MA'], a4, muda_brasil, [251, 146, 60], .35),
    estado('rio-previsto', ['RJ'], a8, a9, [60, 150, 255]),
    estado('norte-previsto', ['AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO'],
           em('f9', 'Norte'), a10, [45, 212, 191], .32),
    estado('maiores-somas', [uf for uf, _ in ranking], a10, a11, [60, 150, 255]),
]

imagens = []
cores_aviso = {'Perigo Potencial': (250, 204, 21), 'Perigo': (251, 146, 60), 'Grande Perigo': (255, 42, 31)}
for a, inicio, fim_aviso in [
    (amarelo, a7, muda_calor), (laranja, a7, muda_calor),
    (laranja_tarde, a7, muda_calor), (umidade, muda_calor, a8),
    (calor, muda_calor, a8), (amarelo_amanha, em('f8', '28,6'), a9),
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
    pin('Campo Grande (MS)', 'Sede estadual', *campo_grande, a2+.42, a3-.12, h=29),
    pin('São Paulo (SP)', 'Enxurradas na capital', *sao_paulo, a3+.42, a4-.12, h=29),
    pin('Rio de Janeiro (RJ)', 'Previsão na capital', *rio, a8+.42, a9-.12, h=29),
]
paineis = []
fontes = [
    {'ini': 0, 'fim': a2, 'html': '<b>CEMADEN · Governo de MS</b> | NASA GIBS / GOES-19'},
]

for fid, (cidade, lon, lat, sensor, valor, palavra) in locais.items():
    x, t, _ = sensores[sensor]
    a, b = ini(fid), seguinte(fid)
    estados.append(estado(fid, [x['uf']], a, b, [60, 150, 255]))
    pinos.append(pin(f'{cidade} ({x["uf"]})', 'Pluviômetro CEMADEN', lon, lat, a+.44, b-.12, h=30))
    paineis.append({'ini': a, 'fim': b, 'k': f'CHUVA MEDIDA · {cidade}',
                    'contador': contagem(valor, 'MM EM 24 H', em(fid, palavra), a, dec=1),
                    'l': f'<style>body.cn .painel .n{{font-size:83px}}</style>Estação {x["nomeestacao"]}'})
    fontes.append({'ini': a, 'fim': b, 'html': f'<b>CEMADEN</b> · estação {sensor} · {b_rt(t)} BRT'})

pontos = []
for uf, pts in focos.items():
    dados = [{'p': p, 'i': i} for i, p in enumerate(pts.values())]
    pontos.append({'id': uf, 'ini': a4 if uf == 'MARANHÃO' else muda_brasil, 'fim': a5,
                   'dados': dados, 'dur': 1.15, 'raio': 3, 'cor': [255, 100, 26]})

hero = [{
    'ini': 0, 'fim': a2,
    'html': f'<div class="t1" style="font-size:116px;margin-bottom:18px">{DATA}</div>'
            '<div class="t3" style="font-size:137px;margin-top:0">126,6 MM</div>'
            '<div class="t4" style="font-size:38px">JI-PARANÁ (RO) · CHUVA EM 24 H</div>'
            '<div class="t4" style="margin-top:18px;font-size:37px;color:#ffb47e">'
            'Emergência em Mato Grosso do Sul</div>',
}]

# A linha do motor reserva 2 °C abaixo e acima das médias. A escala térmica
# usa a mesma projeção vertical e deixa a escala em mm à esquerda.
min_temp, max_temp = min(maximas_medias) - 2, max(maximas_medias) + 2
marcas_temp = []
for grau in range(30, 34):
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
    {'ini': a2, 'fim': a3, 'k': 'EMERGÊNCIA POR CHUVA · MATO GROSSO DO SUL',
     'contador': contagem(emergencias_ms, 'MUNICÍPIOS', em('f2', '22'), a2, LARANJA),
     'l': 'Já tinham decretado emergência até a publicação do decreto estadual em 15/12' + compacto},
    {'ini': a3, 'fim': a4, 'k': 'ENXURRADAS · SÃO PAULO',
     'contador': contagem(vitimas_sp, 'VÍTIMAS', em('f3', '2'), a3),
     'l': 'Temporal de segunda à noite · balanço divulgado em 15/12' + compacto},
    {'ini': a4, 'fim': muda_brasil, 'k': 'FOCOS DE CALOR · MARANHÃO',
     'contador': contagem(maranhao, 'DETECÇÕES', em('f4', '1.575'), a4, LARANJA),
     'l': 'INPE · GOES-19 · 15/12 UTC' + compacto},
    {'ini': muda_brasil, 'fim': a5, 'k': 'FOCOS DE CALOR · BRASIL',
     'contador': contagem(deteccoes, 'DETECÇÕES', em('f4', '4.172'), muda_brasil, LARANJA),
     'l': 'INPE · GOES-19 · 15/12 UTC' + compacto},
    {'ini': a7, 'fim': muda_calor, 'k': 'TEMPESTADE · AVISOS DO INMET',
     'itens': [{'t': a7, 'txt': 'Laranja vigente · áreas de 6 estados'},
               {'t': em('f7', 'tempestade'), 'txt': 'Novo aviso laranja a partir das 12h'}],
     'l': 'Áreas do Centro-Oeste, Sul e Sudeste' + compacto},
    {'ini': muda_calor, 'fim': a8, 'k': 'CALOR E BAIXA UMIDADE',
     'itens': [{'t': muda_calor, 'txt': 'Onda de calor · aviso vermelho'}],
     'l': 'Áreas de BA, GO, MG, PI e TO · até 23h59<br>Baixa umidade · aviso amarelo em áreas do Nordeste até 22h' + compacto},
    {'ini': a8, 'fim': a9, 'k': 'CHUVA PREVISTA · RIO DE JANEIRO',
     'contador': contagem(previsao_rio[1]['chuva'], 'MM EM 17/12', em('f8', '28,6'), a8, dec=1),
     'l': 'Hoje: 7 mm previstos na capital · Open-Meteo' + compacto},
    {'ini': a9, 'fim': a10, 'k': 'CHUVA PREVISTA · 7 DIAS · 27 CAPITAIS',
     'contador': contagem(total7, 'MM SOMADOS', em('f9', 'sábado'), a9, dec=1),
     'grafico': {'rotulos': rotulos, 'series': series, 'marcar': [], 'marcar_x': list(range(7)),
                 'previsto_a_partir': 0, 'ini': a9+.20, 'dur': 1.6,
                 'linha': {'nome': 'Máximas médias (°C)' + eixo_termico,
                           'cor': VERMELHO, 'v': maximas_medias}},
     'itens': [] if CANTO else [
         {'t': em('f9', 'sábado'), 'txt': 'Sáb 19/12 · 148,2 mm somados'},
         {'t': em('f9', 'Norte'), 'txt': 'Capitais do Norte · 250,5 mm'},
         {'t': em('f9', 'Teresina'), 'txt': 'Teresina · máxima prevista de 39,8 °C hoje'},
     ],
     'l': 'Open-Meteo · soma nos pontos das capitais' + compacto},
    {'ini': a10, 'fim': a11, 'k': 'SOMA DOS PLUVIÔMETROS · 24 H',
     'contador': contagem(brasil, 'MM·ESTAÇÃO', em('f10', 'mil'), a10, dec=2),
     'ranking': {'itens': [{'nome': uf, 'v': int(v)} for uf, v in ranking], 'cor': AZUL,
                 'unid': '', 'ini': a10+.3, 'dur': 1.0},
     'itens': [{'t': em('f10', '821,5'), 'txt': '27 capitais · 821,5 mm previstos em 7 dias'}],
     'l': ('CEMADEN · 1.286 pluviômetros<br>Previsão · Open-Meteo'
           '<style>.painel .rk .r .nm{flex:0 0 18%}body.cn .painel .n{font-size:63px}</style>') + compacto},
    {'ini': a11, 'fim': a12, 'k': 'COMENTA AQUI',
     'itens': [{'t': em('f11', 'cidade'), 'txt': 'Como está o clima na sua cidade?'}],
     'l': compacto},
]

for p in paineis:
    c = p.get('contador')
    if c:
        assert p['ini'] <= c['ini'] < c['ini'] + c['dur'] < p['fim'], p['k']


fontes += [
    {'ini': a2, 'fim': a3, 'html': '<b>Governo de MS · Diário Oficial</b> · 15/12'},
    {'ini': a3, 'fim': a4, 'html': '<b>Defesa Civil SP · UOL</b> · balanço de 15/12'},
    {'ini': a4, 'fim': a5, 'html': '<b>INPE Queimadas</b> · GOES-19 · 15/12 UTC'},
    {'ini': a7, 'fim': muda_calor, 'html': '<b>INMET 56716 · 56723 · 56722</b> · avisos coletados às 05h30'},
    {'ini': muda_calor, 'fim': a8, 'html': '<b>INMET 56700 · 56715</b> · onda de calor e baixa umidade'},
    {'ini': a8, 'fim': a9, 'html': '<b>Open-Meteo</b> · previsão no Rio | <b>INMET 56718</b> · aviso de 17/12'},
    {'ini': a9, 'fim': a10, 'html': '<b>Open-Meteo</b> · 16–22/12 · soma em 27 capitais'
                                     + (' · Sáb: 148,2 mm · Norte: 250,5 mm · Teresina: 39,8 °C' if CANTO else '')},
    {'ini': a10, 'fim': a11, 'html': '<b>CEMADEN</b> · mm·estação por UF | <b>Open-Meteo</b> · previsão nas capitais'},
    {'ini': a11, 'fim': a12, 'html': f'CLIMA 24 H · {DATA}'},
]
cta = {'ini': a12, 'fim': DUR + .3, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
ids_inmet = ', '.join(str(a['id']) for a in (amarelo, laranja, laranja_tarde, calor, umidade, amarelo_amanha))

cores = {**dict.fromkeys(('chuva', 'milimetros', 'milimetrosestacao', 'pluviometro', 'pluviometros', 'somados', 'enxurradas'), AZUL),
         **dict.fromkeys(('deteccoes', 'emergencia', 'tempestade', 'laranja'), LARANJA),
         **dict.fromkeys(('graus', 'calor', 'vermelho', 'vitimas'), VERMELHO),
         **dict.fromkeys(('comenta', 'inteligencia', 'artificial', 'inemaclub'), AMARELO)}
lugares = {'rondonia', 'jiparana', 'entreijuis', 'maranhao', 'paulo', 'rio', 'teresina', 'norte'}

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
    'marca': 'INEMA · CLIMA 24 H', 'selo': 'CEMADEN · INMET · OPEN-METEO · ' + DATA[:5],
    'camera': camera, 'sat': sat, 'estados': estados, 'imagens': imagens, 'pontos': pontos, 'pinos': pinos,
    'hero': hero, 'paineis': sorted(paineis, key=lambda p: p['ini']), 'cta': cta, 'fontes': sorted(fontes, key=lambda f: f['ini']), 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';')
print(f'cena.js · {DUR} s · {len(legenda)} blocos · IR {len(quadros)} quadros · '
      f'INMET {ids_inmet} · INPE/GOES-19 {deteccoes} · previsão {total7} mm')
