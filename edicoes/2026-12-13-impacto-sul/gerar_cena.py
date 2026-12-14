#!/usr/bin/env python3
"""Impacto Sul de 13/12/2026: alerta vermelho no Rio Grande do Sul."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "13/12/2026"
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
VERMELHO = [255, 42, 31]
AVISOS = json.loads((B / 'inmet_avisos_ativos.json').read_text())
avisos = {a['id']: a for grupo in ('hoje', 'futuro') for a in AVISOS[grupo]}
contagens = {
    56692: {'41': 399, '42': 295, '43': 497},
    56694: {'41': 99, '42': 167, '43': 497},
    56690: {'41': 135, '42': 206, '43': 497},
    56696: {'43': 145},
    56698: {'41': 399, '42': 295, '43': 385},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
assert (avisos[56696]['inicio'], avisos[56696]['fim']) == ('2026-12-13 21:00', '2026-12-14 09:00')
assert (avisos[56690]['inicio'], avisos[56690]['fim']) == ('2026-12-14 00:00', '2026-12-14 12:00')
assert 'ventos superiores a 100 km/h' in avisos[56696]['riscos'][0]
assert avisos[56698]['inicio'].startswith('2026-12-15')

CENAS = AQUI / 'cenas'
inventario = json.loads((CENAS / 'inventario.json').read_text())
fortes = [item for item in inventario if item['nota'] >= 4]
# Planos adicionais da mesma filmagem e a foto limpa do granizo sem o grafismo.
planos = fortes + [
    {'usado': 'cenas/clip-04', 'fala': 'f3', 'palavra': 'Alegrete'},
    {'usado': 'cenas/clip-05', 'fala': 'f2', 'palavra': 'granizo'},
    {'usado': 'cenas/clip-06', 'fala': 'f6', 'palavra': 'chover'},
    {'usado': 'cenas/real-01.jpg', 'fala': 'f4', 'palavra': 'enorme'},
    {'usado': 'cenas/real-02.jpg', 'fala': 'f5', 'palavra': 'rajadas'},
    {'usado': 'cenas/real-04.jpg', 'fala': 'f3', 'palavra': '126,2'},
]
arquivos = {
    item['usado']: sorted(str(p.relative_to(AQUI)) for p in (AQUI / item['usado']).glob('*.jpg'))
    for item in planos if (AQUI / item['usado']).is_dir()
}
MAX_QUADROS = min(3 * FPS, min(map(len, arquivos.values())))
assert MAX_QUADROS >= MIN_QUADROS


def dividir(a, b):
    """Particiona em trechos de 2,5 a 3 segundos, em quadros inteiros."""
    quantidade = (b - a + MAX_QUADROS - 1) // MAX_QUADROS
    if quantidade <= 0 or b - a < quantidade * MIN_QUADROS:
        return []
    cortes = [a + (b - a) * i // quantidade for i in range(quantidade + 1)]
    return list(zip(cortes, cortes[1:]))


def distribuir_cenas():
    final = round(FPS * DUR)
    alvo = round(FPS * ini('f5'))
    for tamanho in (135, 126, 120):
        for delta in sorted(range(-42, 43), key=abs):
            a, b = alvo + delta, alvo + delta + tamanho
            esquerda, direita = dividir(90, a), dividir(b, final)
            if esquerda and direita and len(esquerda + direita) >= len(planos):
                return a, b, esquerda + direita
    # Se o tempo do avatar encolher, o mapa cede lugar aos registros.
    slots = dividir(90, final)
    assert len(slots) >= len(fortes), (DUR, len(fortes))
    return 90, 90, slots


mapa_ini, mapa_fim, slots = distribuir_cenas()
CAPA, MAP0, MAP1 = 3, mapa_ini / FPS, mapa_fim / FPS
telas = [{'src': 'capa-dia/abertura.png', 'ini': 0, 'fim': CAPA, 'fade': 0, 'zoom': 0}]
centros = [(a + b) / (2 * FPS) for a, b in slots]
planos = planos[:len(slots)]
alvos = [em(item['fala'], item['palavra']) for item in planos]
linhas, colunas = linear_sum_assignment([[(t - alvo) ** 2 for t in centros] for alvo in alvos])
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
        if centros[j] < ini('f4'):
            candidatos = [k for k in candidatos if planos[k]['fala'] in {'f2', 'f3'}]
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
    if caminho.endswith(('clip-01', 'real-01.jpg')):
        item['selo'] = 'GRANIZO NA ARGENTINA'
    if caminho.endswith(('clip-02', 'clip-06', 'real-02.jpg')):
        item['selo'] = 'REGISTRO DE DANOS'
    if caminho.endswith(('clip-03', 'clip-04', 'clip-05', 'real-04.jpg')):
        item['selo'] = 'ALAGAMENTO · REGIÃO DE URUGUAIANA'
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

# O infravermelho mostra o observado; a malha usa a sobreposição prevista de 0h a 9h.
SUL = {'lon': -53.1, 'lat': -28.35 if CANTO else -28., 'zoom': 5.92, 'pitch': 0, 'bearing': 0}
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

    cores = [(56696, (*VERMELHO, 170)), (56690, (*LAR, 130)), (56692, (*AMA, 69))]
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
    estados = [{'id': uf, 'ini': MAP0, 'fim': MAP1, 'ufs': [uf], 'cor': cor, 'alfa': .08}
               for uf, cor in [('RS', VERMELHO), ('SC', LAR), ('PR', LAR)]]
    for aid, cor in [(56692, AMA), (56690, LAR), (56696, VERMELHO)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    bbox = [-61, -39, -44, -20]
    pintar_municipios(CENAS / 'avisos-inmet.png', bbox)
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': bbox,
                    'ini': MAP0, 'fim': MAP1, 'fade': .16})
    for nome, codigo, aviso, lon, lat, haste in [
        ('Cascavel · PR', '4104808', 56690, -53.46, -24.96, 32),
        ('São Miguel do Oeste · SC', '4217204', 56690, -53.51, -26.73, 18),
        ('Santa Rosa · RS', '4317202', 56696, -54.48, -27.87, 38),
        ('Uruguaiana · RS', '4322400', 56696, -57.09, -29.75, 20),
    ]:
        assert codigo in municipios[aviso], codigo
        pinos.append({
            'nome': nome, 'lon': lon, 'lat': lat, 'h': haste, 'ini': MAP0, 'fim': MAP1,
            'sub': 'Vermelho' if aviso == 56696 else 'Laranja',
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
                 'tempos': locais, 'ini': MAP0, 'fim': MAP1, 'dur': MAP1-MAP0, 'alfa': .65,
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
    painel('f1', 'RIO GRANDE DO SUL · INMET', 'Aviso vermelho', 'Das 21h às 9h', desde=CAPA),
    painel('f2', 'REGIÃO DE URUGUAIANA · RS', 'Alagamentos e granizo', 'Noite de sábado para domingo'),
    contador('f3', 'ALEGRETE · CHUVA MEDIDA', '126,2', 126.2, 'mm', 'Estação Ibirapuitã · 24 horas', dec=1),
    painel('f4', 'INSTABILIDADE VEIO DA ARGENTINA', 'Temporais avançam pelo Sul'),
    contador('f5', 'OESTE GAÚCHO · PREVISÃO', '100', 100, 'km/h', 'Rajadas podem passar desse valor'),
    painel('f6', 'EXTREMO OESTE DE SC · PREVISÃO', 'Chuva forte isolada'),
    contador('f6', 'SANTA CATARINA · PREVISÃO', '206', 206, 'municípios', 'Aviso laranja · segunda de manhã'),
    painel('f7', 'OESTE DO PARANÁ · PREVISÃO', 'Cascavel em aviso laranja'),
    contador('f7', 'PARANÁ · PREVISÃO', '135', 135, 'municípios', 'Aviso laranja · segunda de manhã'),
    painel('f8', 'SUL · PREVISÃO', 'Segunda com temporais', 'Terça com aviso amarelo'),
    painel('f9', '', 'COMO ESTÁ O CLIMA', 'NA SUA CIDADE?'),
]
if MAP1 > MAP0:
    paineis.append(painel('f5', 'INMET · PREVISÃO DE 0H A 9H', 'Segunda, 14 de dezembro',
                          desde=MAP0, ate=MAP1))
paineis.sort(key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])
paineis = [p for p in paineis if p['fim'] > p['ini']]

fontes = [
    {'ini': ini('f2'), 'fim': fim('f2'), 'html': f'<b>Meteorologia · {DATA}</b>'},
    {'ini': ini('f3'), 'fim': fim('f3'), 'html': '<b>Cemaden</b> · Ibirapuitã, Alegrete · acumulado até 21h BRT'},
    {'ini': ini('f4'), 'fim': MAP0 if MAP1 > MAP0 else fim('f4'), 'html': f'<b>Meteorologia · {DATA}</b>'},
    {'ini': MAP0, 'fim': MAP1, 'html': '<b>INMET</b> · previsão de segunda, 0h–9h · <b>NOAA/GOES-19</b>'},
    {'ini': max(ini('f5'), MAP1), 'fim': fim('f8'), 'html': '<b>INMET</b> · avisos de tempestade'},
]
cta = {'ini': ini('f10'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f10', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "pancadas": "#5ec8ff",
         "tempestade": "#ff8a80", "granizo": "#ff8a80",
         "aviso": "#ffb456", "atencao": "#ffb456", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "santa", "catarina", "parana", "gaucho",
         "uruguaiana", "alegrete", "argentina", "cascavel", "gaucho", "inemaclub"}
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
    'selo': f'INMET{" · NOAA" if SAT and SAT.get("ir") else ""} · {DATA}',
    'camera': camera, 'sat': SAT, 'telas': sorted(telas, key=lambda t: t['ini']), 'estados': estados, 'alertas': alertas,
    'pinos': pinos, 'imagens': imagens, 'hero': [], 'paineis': paineis, 'cta': cta,
    'fontes': fontes, 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';\n')
print(f'cena.js: {DUR:.2f} s, {len(telas)} telas, {len(fortes)} cenas fortes, mapa {MAP0:.2f}–{MAP1:.2f} s')
