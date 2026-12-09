#!/usr/bin/env python3
"""Impacto Sul de 08/12/2026: enxurrada no Paraná e aviso nos três estados."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "08/12/2026"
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
    56643: {'41': 73},
    56629: {'41': 348, '42': 295, '43': 410},
    56637: {'41': 399, '42': 295, '43': 497},
    56641: {'41': 318, '42': 8},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
assert avisos[56643]['fim'] == '2026-12-08 23:59'
assert '4110607' in municipios[56643]
assert all(avisos[i]['fim'] == '2026-12-09 23:59' for i in (56629, 56637))
assert avisos[56641]['fim'] == '2026-12-10 23:59'
assert {'4107207', '4204202', '4314100'} <= municipios[56629]
assert '100 mm/dia' in avisos[56629]['riscos'][0]

inventario = json.loads((AQUI / 'cenas/inventario.json').read_text())
clipes = [x for x in inventario if x['nota'] >= 4]
arquivos = {}
for clipe in clipes:
    for caminho in [clipe['usado'], *clipe.get('alternativas', [])]:
        arquivos[caminho] = sorted(str(p.relative_to(AQUI)) for p in (AQUI / caminho).glob('*.jpg'))
assert all(len(q) >= MIN_QUADROS for q in arquivos.values())
MAX_QUADROS = min(FPS * 3, min(map(len, arquivos.values()))) - 1
alvos = [em(x['fala'], x['palavra']) for x in clipes]


def dividir(a, b, minimo=0):
    """Particiona em trechos de 2,5 a 3 segundos, em quadros inteiros."""
    n = max(minimo, (b - a + MAX_QUADROS - 1) // MAX_QUADROS)
    if n <= 0 or b - a < n * MIN_QUADROS:
        return []
    cortes = [a + (b - a) * i // n for i in range(n + 1)]
    return list(zip(cortes, cortes[1:]))


def distribuir_cenas():
    fim_quadro = round(FPS * DUR)
    alvo_mapa = round(FPS * (em('f4', 'Paraguai') - .65))
    capa = FPS * 3
    for tamanho in (132, 120, 90):
        for delta in sorted(range(-32, 33), key=abs):
            a = alvo_mapa + delta
            b = a + tamanho
            esquerda, direita = dividir(capa, a), dividir(b, fim_quadro)
            slots = esquerda + direita
            if esquerda and direita and len(slots) >= len(clipes):
                return capa, a, b, slots
    # A versão com avatar pode encurtar. Os clipes fortes têm prioridade.
    slots = dividir(capa, fim_quadro, len(clipes))
    if len(slots) >= len(clipes):
        return capa, capa, capa, slots
    raise ValueError(f'{DUR:.2f} s para {len(clipes)} cenas fortes')


capa, mapa_ini, mapa_fim, slots = distribuir_cenas()
CAPA, MAP0, MAP1 = (t / FPS for t in (capa, mapa_ini, mapa_fim))
telas = [{'src': 'capa-dia/abertura.png', 'ini': 0, 'fim': CAPA, 'fade': 0, 'zoom': 0}]
fontes = []

centros = [(a + b) / (2 * FPS) for a, b in slots]
custos = [[abs(meio - alvo) for meio in centros] for alvo in alvos]
linhas, colunas = linear_sum_assignment(custos)
reservas = dict(zip(map(int, colunas), map(int, linhas)))
historico = []
repeticoes = Counter()
for j, (a, b) in enumerate(slots):
    meio = centros[j]
    i = reservas.get(j)
    if i is None:
        recente = historico[-2:]
        proximo = reservas.get(j + 1)
        if meio < ini('f3'):
            candidatos = (0, 1)
        elif meio < ini('f4'):
            candidatos = (0, 1, 2)
        elif ini('f7') <= meio < fim('f8'):
            candidatos = (2, 4)
        else:
            candidatos = (2, 3, 4)

        def custo_repeticao(k):
            consecutivo = (historico and k == historico[-1]) or k == proximo
            return (min(10, abs(alvos[k] - meio)) + repeticoes[k] * 7
                    + 18 * (k in recente) + 100 * consecutivo)

        i = min(candidatos, key=custo_repeticao)
    clipe = clipes[i]
    caminho = clipe['usado']
    if j not in reservas and clipe.get('alternativas'):
        variantes = [clipe['usado'], *clipe['alternativas']]
        caminho = variantes[repeticoes[i] % len(variantes)]
    repeticoes[i] += 1
    historico.append(i)
    tela = {
        'seq': arquivos[caminho][:b-a], 'fps': FPS, 'ini': a / FPS,
        'fim': DUR if j == len(slots) - 1 else b / FPS, 'fade': .14, 'zoom': .012,
    }
    lugar = clipe['lugar']
    tela['selo'] = f'REGISTRO DE TERÇA · {lugar}' if lugar else 'REGISTRO DE TERÇA'
    telas.append(tela)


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

# Áreas de aviso de quarta com o infravermelho observado nesta terça.
SUL = {'lon': -52.05, 'lat': -27.0 if CANTO else -27.75, 'zoom': 5.98, 'pitch': 0, 'bearing': 0}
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

    for uf in ('41', '42', '43'):
        malha = json.loads((AQUI.parents[1] / 'geo' / f'mun{uf}.json').read_text())
        for f in malha['features']:
            codigo = str(f['properties']['id'])
            if codigo in municipios[56629]:
                cor = (*LAR, 133)
            elif codigo in municipios[56637]:
                cor = (*AMA, 74)
            else:
                continue
            geo = f['geometry']
            poligonos = [geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates']
            for exterior, *buracos in poligonos:
                pincel.polygon(pontos(exterior), fill=cor, outline=(20, 28, 35, 58))
                for anel in buracos:
                    pincel.polygon(pontos(anel), fill=(0, 0, 0, 0))
    mascara.save(destino)


if MAP1 > MAP0:
    estados = [{'id': uf, 'ini': MAP0, 'fim': MAP1, 'ufs': [uf], 'cor': AMA, 'alfa': .08}
               for uf in ('RS', 'SC', 'PR')]
    for aid, cor in [(56637, AMA), (56629, LAR)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    bbox = [-61, -39, -44, -20]
    pintar_municipios(AQUI / 'cenas/avisos-inmet.png', bbox)
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': bbox,
                    'ini': MAP0, 'fim': MAP1, 'fade': .20})
    for nome, codigo, aviso, lon, lat in [
        ('Dois Vizinhos · PR', '4107207', 56629, -53.06, -25.74),
        ('Chapecó · SC', '4204202', 56629, -52.62, -27.10),
        ('Passo Fundo · RS', '4314100', 56629, -52.41, -28.26),
    ]:
        assert codigo in municipios[aviso], codigo
        pinos.append({'nome': nome, 'lon': lon, 'lat': lat, 'h': 24, 'ini': MAP0, 'fim': MAP1})
    web = AQUI / 'sat/web'
    SAT = {'base': suavizar_borda(web / 'geocolor.jpg'), 'bbox': [-76, -35, -33, 7],
           'tint': [135, 150, 164],
           'fundo': {'src': 'sat/web/mundo.jpg', 'bbox': [-180, -60, 180, 75], 'tint': [135, 150, 164]}}
    if MAP1 - MAP0 >= 4:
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
                     'tempos': locais, 'ini': MAP0, 'fim': MAP1, 'dur': MAP1-MAP0, 'alfa': .77,
                     'rotulo': f'Satélite · infravermelho · {locais[0]}–{locais[-1]}'}


def painel(fid, titulo, *linhas, desde=None, ate=None):
    inicio = ini(fid) if desde is None else desde
    return {'ini': inicio, 'fim': fim(fid) if ate is None else ate, 'k': titulo,
            'itens': [{'t': inicio+.14*i, 'txt': txt} for i, txt in enumerate(linhas)]}


def contador(fid, titulo, valor, unid, detalhe, ate=None):
    a = em(fid, str(valor)) - 1.0
    return {'ini': max(1 / FPS, a), 'fim': fim(fid) if ate is None else ate, 'k': titulo, 'l': detalhe,
            'contador': {'de': 0, 'ate': valor, 'ini': a, 'dur': 1.0, 'cor': '#FACC15', 'unid': unid}}


paineis = [
    painel('f1', 'SUDOESTE DO PARANÁ · PREVISÃO', 'Até 100 mm nesta quarta', desde=CAPA),
    painel('f2', 'IPORÃ · PR · REGISTRO', 'Enxurrada corta vias', 'Casas e áreas rurais atingidas'),
    contador('f3', 'CAPITÃO LEÔNIDAS MARQUES · PR', 49, 'mm', 'Cerca de 49 mm em 6 h · medição'),
    painel('f4', 'DOIS VIZINHOS · PR · REGISTRO', 'Nuvens carregadas no fim da tarde',
           ate=min(em('f4', 'Paraguai') - .8, MAP0) if MAP1 > MAP0 else em('f4', 'Paraguai') - .8),
    contador('f5', 'OESTE E NOROESTE DO PR · ESTA NOITE', 73, 'municípios',
             'Aviso amarelo até 23h59 · inclui Iporã'),
    contador('f6', 'PARANÁ · QUARTA · PREVISÃO', 348, 'municípios',
             'Aviso laranja · Dois Vizinhos'),
    contador('f7', 'SANTA CATARINA · QUARTA · PREVISÃO', 295, 'municípios',
             'Aviso laranja · Chapecó'),
    contador('f8', 'RIO GRANDE DO SUL · QUARTA · PREVISÃO', 410, 'municípios',
             'Aviso laranja · Passo Fundo'),
    painel('f9', 'QUINTA · PREVISÃO', 'Aviso laranja no PR e no oeste de SC',
           desde=em('f9', 'quinta')),
    painel('f10', '', 'COMO ESTÁ O CLIMA', 'NA SUA CIDADE?'),
]
paineis = sorted((p for p in paineis if p['fim'] > p['ini']), key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])


def fonte(desde, ate, html):
    if ate > desde:
        fontes.append({'ini': desde, 'fim': ate, 'html': html})


meteo = f'<b>Meteorologia · {DATA}</b>'
fonte(CAPA, ini('f2'), '<b>INMET</b> · previsão de quarta · aviso laranja')
fonte(ini('f2'), ini('f3'), f'{meteo} · registro de Iporã')
fonte(ini('f3'), ini('f4'), '<b>Cemaden</b> · estação Bom Jesus · 20h20')
if MAP1 > MAP0:
    fonte(ini('f4'), MAP0, f'{meteo} · registro e avanço da instabilidade')
    fonte(MAP0, MAP1, '<b>INMET · quarta-feira</b> · avisos amarelo e laranja')
    fonte(MAP1, ini('f5'), f'{meteo} · avanço da instabilidade')
else:
    fonte(ini('f4'), ini('f5'), f'{meteo} · registro e avanço da instabilidade')
fonte(ini('f5'), ini('f6'), '<b>INMET</b> · aviso amarelo vigente nesta terça')
inicio_quinta = em('f9', 'quinta')
fonte(ini('f6'), inicio_quinta, '<b>INMET</b> · aviso laranja válido na quarta')
fonte(inicio_quinta, fim('f9'), '<b>INMET</b> · aviso laranja válido na quinta')
cta = {'ini': ini('f11'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f11', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "pancadas": "#5ec8ff",
         "tempestade": "#ff8a80", "granizo": "#ff8a80",
         "aviso": "#ffb456", "atencao": "#ffb456", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "santa", "catarina", "parana", "gaucho",
         "ipora", "paraguai", "chapeco", "vizinhos", "passo", "fundo", "inemaclub"}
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
legenda[0]['ini'] = max(1 / FPS, legenda[0]['ini'])
for a, b in zip(legenda, legenda[1:]):
    a['fim'] = b['ini']


C = {
    'layout': 'canto' if CANTO else 'avatar' if AVATAR else 'cheio',
    'padding_baixo': 640 if CANTO else 820, 'padding_topo': 180,
    'duracao': DUR, 'marca': 'INEMA · IMPACTO SUL',
    'selo': f'INMET · Cemaden{" · NOAA" if SAT and SAT.get("ir") else ""} · {DATA}',
    'camera': camera, 'sat': SAT, 'telas': telas, 'estados': estados, 'alertas': alertas,
    'pinos': pinos, 'imagens': imagens, 'hero': [], 'paineis': paineis, 'cta': cta,
    'fontes': fontes, 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';\n')
print(f'cena.js: {DUR:.2f} s, {len(telas)} telas, {len(clipes)} cenas fortes, mapa {MAP0:.2f}–{MAP1:.2f} s')
