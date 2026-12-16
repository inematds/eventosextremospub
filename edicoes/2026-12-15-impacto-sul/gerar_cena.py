#!/usr/bin/env python3
"""Impacto Sul de 15/12/2026: enxurradas no Paraná e avisos no Sul."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "15/12/2026"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / (os.environ.get("TEMPOS") or ("avatar/tempos.json" if AVATAR else "tempos.json"))).read_text())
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


ROT = {f["id"]: f.get("legenda") or f["fala"] for f in json.loads((AQUI / "falas.json").read_text())}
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
DUR = round(fim(T[-1]["id"]), 3)
FIM_VIDEO = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(AQUI / "avatar/avatar.mp4")], capture_output=True, text=True).stdout or DUR) if AVATAR else DUR
FIM_VIDEO = min(FIM_VIDEO, DUR)   # o compor_avatar corta no fim do avatar: a última cena vale até aqui
DUR = FIM_VIDEO if AVATAR else DUR
FPS = 30
MIN_QUADROS = 75
AMA = [250, 204, 21]
LAR = [255, 140, 26]
AVISOS = json.loads((B / 'inmet_avisos_ativos.json').read_text())
avisos = {a['id']: a for grupo in ('hoje', 'futuro') for a in AVISOS[grupo]}
contagens = {
    56707: {'41': 399, '42': 295, '43': 79},
    56712: {'41': 313, '42': 15},
    56716: {'41': 138},
    56718: {'41': 186},
    56721: {'41': 399, '42': 295, '43': 497},
    56722: {'41': 56},
    56723: {'41': 66},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
for aid in (56707, 56712):
    assert avisos[aid]['fim'] == '2026-12-15 23:59', aid
assert avisos[56712]['severidade'] == 'Perigo'
assert avisos[56707]['severidade'] == 'Perigo Potencial'
assert avisos[56718]['inicio'] == '2026-12-17 00:00'

capitais = json.loads((B / 'openmeteo_capitais_3d.json').read_text())
curitiba = next(p['daily'] for p in capitais if abs(p['latitude'] + 25.41) < .1
                and abs(p['longitude'] + 49.24) < .1)
assert curitiba['precipitation_sum'][curitiba['time'].index('2026-12-16')] == 33.1

CENAS = AQUI / 'cenas'
inventario = json.loads((CENAS / 'inventario.json').read_text())
fortes = [item for item in inventario if item['nota'] >= 4]
planos = fortes
arquivos = {
    item['usado']: sorted(str(p.relative_to(AQUI)) for p in (AQUI / item['usado']).glob('*.jpg'))
    for item in planos if (AQUI / item['usado']).is_dir()
}
MAX_QUADROS = min(3 * FPS, min(map(len, arquivos.values())))
assert MAX_QUADROS >= MIN_QUADROS


def dividir(a, b, minimo=0):
    """Particiona em trechos de 2,5 a 3 segundos, em quadros inteiros."""
    quantidade = max(minimo, (b - a + MAX_QUADROS - 1) // MAX_QUADROS)
    if quantidade <= 0 or b - a < quantidade * MIN_QUADROS:
        return []
    cortes = [a + (b - a) * i // quantidade for i in range(quantidade + 1)]
    return list(zip(cortes, cortes[1:]))


def distribuir_cenas():
    final = round(FPS * DUR)
    alvo = round(FPS * (ini('f6') - 1))
    for tamanho in (126, 120):
        for delta in sorted(range(-42, 43), key=abs):
            a, b = alvo + delta, alvo + delta + tamanho
            esquerda, direita = dividir(90, a), dividir(b, final)
            if esquerda and direita and len(esquerda + direita) >= len(planos):
                return a, b, esquerda + direita
    # Se o tempo do avatar encolher, o mapa cede lugar aos registros.
    slots = dividir(90, final, minimo=len(fortes))
    assert len(slots) >= len(fortes), (DUR, len(fortes))
    return 90, 90, slots


mapa_ini, mapa_fim, slots = distribuir_cenas()
CAPA, MAP0, MAP1 = 3, mapa_ini / FPS, mapa_fim / FPS
telas = [{'src': 'capa-dia/abertura.png', 'ini': 0, 'fim': CAPA, 'fade': 0, 'zoom': 0}]
centros = [(a + b) / (2 * FPS) for a, b in slots]
planos = planos[:len(slots)]
alvos = [em(item['fala'], item['palavra']) for item in planos]


def video_do_relato(t):
    if t < ini('f3'):
        return 'v3'
    if t < ini('f4'):
        return 'v2'
    if t < ini('f6'):
        return 'v1'
    return None


def custo_plano(item, alvo, t):
    video = video_do_relato(t)
    # Registros excedentes entram na previsão ou no fecho, preservando o lugar dos relatos.
    troca_de_lugar = 1600 if video and video != item['video'] else 0
    # O resgate e a ruptura pedem o plano da ação ou do estrago no momento da fala.
    peso = 12 if item['palavra'] in {'resgate', 'localizar', 'rompeu', 'veículo', '387'} else 1
    return peso * (t - alvo) ** 2 + troca_de_lugar


linhas, colunas = linear_sum_assignment([
    [custo_plano(item, alvo, t) for t in centros]
    for item, alvo in zip(planos, alvos)
])
assert len(linhas) == len(planos)
reservas = dict(zip(map(int, colunas), map(int, linhas)))
historico = []
repeticoes = Counter()
for j, (a, b) in enumerate(slots):
    i = reservas.get(j)
    if i is None:
        recente = historico[-4:]
        proximo = reservas.get(j + 1)

        def custo_repeticao(k):
            consecutivo = (historico and k == historico[-1]) or k == proximo
            return (min(6, abs(alvos[k] - centros[j]) / 3) + repeticoes[k] * 9
                    + 30 * (k in recente) + 100 * consecutivo)

        candidatos = range(len(planos))
        video = video_do_relato(centros[j])
        if video:
            candidatos = [k for k in candidatos if planos[k]['video'] == video]
        i = min(candidatos, key=custo_repeticao)
    caminho = planos[i]['usado']
    item = {'ini': a / FPS, 'fim': DUR if j == len(slots) - 1 else b / FPS,
            'fade': .13, 'zoom': .025}
    if caminho in arquivos:
        quadros = arquivos[caminho]
        primeiro = (len(quadros) - (b - a)) if repeticoes[i] % 2 else 0
        item.update(seq=quadros[primeiro:primeiro + b - a], fps=FPS)
    else:
        item['src'] = caminho
    if planos[i]['video'] == 'v2':
        item['selo'] = 'ICARAÍMA · PR'
    elif planos[i]['video'] == 'v3' and planos[i]['inicio_clipe'] < 43:
        item['selo'] = 'IVAIPORÃ · PR'
    elif planos[i]['video'] == 'v1':
        item['selo'] = 'REGISTRO DE CHUVA'
    else:
        item['selo'] = 'REGISTRO DE ENXURRADA'
    if j + 1 < len(slots) and b == mapa_ini:
        item['fade'] = .001
    telas.append(item)
    repeticoes[i] += 1
    historico.append(i)


def suavizar_borda(src, infravermelho=False):
    """Transição geográfica da imagem regional para o fundo global."""
    destino = src.with_name(src.stem + "-camada.webp")
    if not destino.exists() or destino.stat().st_mtime < src.stat().st_mtime:
        with Image.open(src) as original:
            img = original.convert("RGBA")
        w, h = img.size
        margem = .15 if infravermelho else .25
        mx, my = round(w * margem), round(h * margem)
        x, y = Image.new("L", (w, 1)), Image.new("L", (1, h))
        x.putdata([round(255 * min(1, i / mx, (w-1-i) / mx)) for i in range(w)])
        y.putdata([round(255 * min(1, i / my, (h-1-i) / my)) for i in range(h)])
        borda = ImageChops.multiply(x.resize((w, h)), y.resize((w, h)))
        if infravermelho:
            # A paleta GOES realça as nuvens frias em cores. Torna o fundo
            # cinza transparente para manter a continuidade com o mapa.
            r, g, b, _ = img.split()
            amplitude = ImageChops.subtract(ImageChops.lighter(ImageChops.lighter(r, g), b),
                                            ImageChops.darker(ImageChops.darker(r, g), b))
            opacidade = amplitude.point([min(255, max(0, (v-12)*7)) for v in range(256)])
            img.putalpha(ImageChops.multiply(borda, opacidade))
        else:
            img.putalpha(borda.point(lambda v: round(v * .48)))
        img.save(destino, quality=88)
    return str(destino.relative_to(AQUI))

# Infravermelho do dia com a malha de avisos que vale até 23h59.
SUL = {'lon': -52.6, 'lat': -27.25 if CANTO else -26.9, 'zoom': 5.62, 'pitch': 0, 'bearing': 0}
camera = [{'t': 0, **SUL}, {'t': DUR, **SUL}]
SAT, estados, alertas, pinos, imagens = None, [], [], [], []


def pintar_municipios(destino, bbox):
    """Rasteriza a malha local porque geo-br.js só contém as UFs."""
    w, h = 1700, 1900
    oeste, sul, leste, norte = bbox
    mascara = Image.new('RGBA', (w, h))
    pincel = ImageDraw.Draw(mascara)

    def pontos(anel):
        return [((lon - oeste) / (leste - oeste) * w,
                 (norte - lat) / (norte - sul) * h) for lon, lat in anel]

    cores = [(56712, (*LAR, 138)), (56707, (*AMA, 93))]
    for uf in ('41', '42', '43'):
        malha = json.loads((AQUI.parents[1] / 'geo' / f'mun{uf}.json').read_text())
        for f in malha['features']:
            codigo = str(f['properties']['id'])
            cor = next((rgba for aid, rgba in cores if codigo in municipios[aid]), None)
            if cor is None:
                continue
            geo = f['geometry']
            poligonos = [geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates']
            for exterior, *buracos in poligonos:
                pincel.polygon(pontos(exterior), fill=cor, outline=(20, 28, 35, 58))
                for anel in buracos:
                    pincel.polygon(pontos(anel), fill=(0, 0, 0, 0))
    mascara.save(destino)


if MAP1 > MAP0:
    estados = [{'id': uf, 'ini': MAP0, 'fim': MAP1, 'ufs': [uf], 'cor': cor, 'alfa': .09}
               for uf, cor in [('RS', AMA), ('SC', AMA), ('PR', LAR)]]
    for aid, cor in [(56707, AMA), (56712, LAR)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    bbox = [-61, -36, -44, -20]
    pintar_municipios(CENAS / 'avisos-inmet.png', bbox)
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': bbox,
                    'ini': MAP0, 'fim': MAP1, 'fade': .12})
    for nome, codigo, aviso, lon, lat, haste in [
        ('Icaraíma · PR', '4110607', 56712, -53.62, -23.39, 42),
        ('Ivaiporã · PR', '4111506', 56712, -51.68, -24.25, 21),
        ('São Miguel do Oeste · SC', '4217204', 56707, -53.51, -26.73, 88),
        ('Alpestre · RS', '4300505', 56707, -53.03, -27.25, 14),
    ]:
        assert codigo in municipios[aviso], codigo
        pinos.append({
            'nome': nome, 'lon': lon, 'lat': lat, 'h': haste, 'ini': MAP0, 'fim': MAP1,
            'sub': 'Laranja' if aviso == 56712 else 'Amarelo',
        })
    web = AQUI / 'sat/web'
    SAT = {'base': suavizar_borda(web / 'geocolor.jpg'), 'bbox': [-76, -35, -33, 7],
           'tint': [135, 150, 164],
           'fundo': {'src': 'sat/web/mundo.jpg', 'bbox': [-180, -60, 180, 75], 'tint': [135, 150, 164]}}
    horas = json.loads((web / 'ir_tempos.json').read_text())
    quadros_ir = []
    for i in range(max(0, len(horas)-12), len(horas)):
        src = web / f'ir{i:02}.jpg'
        with Image.open(src) as img:
            contraste = ImageStat.Stat(img.convert('L').resize((128, 128))).stddev[0]
        if contraste >= 3:
            quadros_ir.append((i, src))
    quadros_ir = quadros_ir[-8:]
    assert len(quadros_ir) >= 2
    locais = [datetime.fromisoformat(horas[i]).astimezone(timezone(timedelta(hours=-3))).strftime('%H:%M')
              for i, _ in quadros_ir]
    SAT['ir'] = {'frames': [suavizar_borda(src, infravermelho=True) for _, src in quadros_ir],
                 'tempos': locais, 'ini': MAP0, 'fim': MAP1, 'dur': MAP1-MAP0, 'alfa': .46,
                 'rotulo': f'Satélite · infravermelho · {locais[0]}–{locais[-1]} BRT'}


def painel(fid, titulo, *linhas, desde=None, ate=None):
    inicio = ini(fid) if desde is None else desde
    return {'ini': inicio, 'fim': fim(fid) if ate is None else ate, 'k': titulo,
            'itens': [{'t': inicio + .14*i, 'txt': txt} for i, txt in enumerate(linhas)]}


def contador(fid, titulo, palavra, valor, unid, detalhe, dec=0):
    a = em(fid, palavra) - 1.0
    return {'ini': max(CAPA, a), 'fim': fim(fid), 'k': titulo, 'l': detalhe,
            'contador': {'de': 0, 'ate': valor, 'ini': a, 'dur': 1.0, 'cor': '#FACC15',
                         'unid': unid, 'dec': dec}}


paineis = [
    painel('f1', 'OCORRÊNCIA · PARANÁ', 'Van arrastada em Ivaiporã', desde=CAPA),
    contador('f2', 'IVAIPORÃ · RESGATE', '3', 3, 'horas', 'Localização do casal em cerca de 2 a 3 h'),
    painel('f3', 'NOROESTE DO PARANÁ', 'Estrada rompida', 'Entre Icaraíma e Ivaté'),
    contador('f4', 'EXTREMO NOROESTE GAÚCHO · MEDIÇÃO', '387', 387, 'mm', '24 h · pluviômetros domésticos · segunda, 14/12'),
    painel('f5', 'OESTE CATARINENSE', 'Chuva forte', 'El Niño favorece a instabilidade'),
    contador('f6', 'PARANÁ · AVISO LARANJA', '313', 313, 'municípios', 'INMET · previsão até 23h59'),
    contador('f6', 'SANTA CATARINA · AVISO LARANJA', '15', 15, 'municípios', 'INMET · previsão até 23h59'),
    contador('f6', 'RIO GRANDE DO SUL · AVISO AMARELO', '79', 79, 'municípios', 'INMET · previsão até 23h59'),
    contador('f7', 'CURITIBA · PREVISÃO', '33,1', 33.1, 'mm', 'Chuva prevista na quarta, 16/12', dec=1),
    painel('f8', 'PARANÁ · PREVISÃO', 'Chuva na quinta', 'Norte e centro do estado', ate=em('f8', 'sábado')),
    painel('f8', 'SUL · PREVISÃO', 'Chuva volta no sábado', desde=em('f8', 'sábado')),
    painel('f9', '', 'COMO ESTÁ O CLIMA', 'NA SUA CIDADE?'),
]
if MAP1 > MAP0:
    paineis.append(painel('f6', 'INMET · PREVISÃO ATÉ 23H59', 'Avisos de tempestade',
                          desde=MAP0, ate=min(MAP1, em('f6', '313') - 1)))
paineis.sort(key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])
paineis = [p for p in paineis if p['fim'] > p['ini']]

fontes = [
    {'ini': CAPA, 'fim': MAP0 if MAP1 > MAP0 else ini('f6'), 'html': f'<b>Meteorologia · {DATA}</b>'},
    {'ini': MAP0, 'fim': MAP1, 'html': '<b>INMET</b> · avisos até 23h59 BRT · <b>NOAA/GOES-19</b>'},
    {'ini': max(ini('f6'), MAP1), 'fim': fim('f6'), 'html': '<b>INMET</b> · avisos de tempestade'},
    {'ini': ini('f7'), 'fim': fim('f7'), 'html': '<b>Open-Meteo</b> · acumulado diário previsto'},
    {'ini': ini('f8'), 'fim': fim('f8'), 'html': f'<b>Meteorologia · {DATA}</b>'},
]
fontes = [f for f in fontes if f['fim'] > f['ini']]
cta = {'ini': ini('f10'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f10', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "enxurrada": "#ff8a80",
         "tempestade": "#ff8a80", "cratera": "#ff8a80",
         "aviso": "#ffb456", "resgate": "#ffb456", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "santa", "catarina", "parana", "gaucho",
         "ivaipora", "icaraima", "ivate", "curitiba", "inemaclub"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        if bloco and len(" ".join(b["w"] for b in bloco) + " " + w) > 19:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": t["palavras"][i - 1]["f"] + .12, "palavras": bloco})
            bloco = []
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
# A abertura já traz o gancho escrito.
legenda = [b for b in legenda if b['fim'] > CAPA]
legenda[0]['ini'] = max(CAPA, legenda[0]['ini'])
for a, b in zip(legenda, legenda[1:]):
    a['fim'] = b['ini']


C = {
    'layout': 'canto' if CANTO else 'avatar' if AVATAR else 'cheio',
    'padding_baixo': 640 if CANTO else 820, 'padding_topo': 180,
    'duracao': DUR, 'marca': 'INEMA · IMPACTO SUL',
    'selo': f'INMET · Open-Meteo{" · NOAA" if SAT and SAT.get("ir") else ""} · {DATA}',
    'camera': camera, 'sat': SAT, 'telas': sorted(telas, key=lambda t: t['ini']), 'estados': estados, 'alertas': alertas,
    'pinos': pinos, 'imagens': imagens, 'hero': [], 'paineis': paineis, 'cta': cta,
    'fontes': fontes, 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';\n')
print(f'cena.js: {DUR:.2f} s, {len(telas)} telas, {len(fortes)} cenas fortes, mapa {MAP0:.2f}–{MAP1:.2f} s')
