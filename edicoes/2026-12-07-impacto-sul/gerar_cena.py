#!/usr/bin/env python3
"""Impacto Sul de 07/12/2026: estragos em Santa Cruz e previsão nos três estados."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "07/12/2026"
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
    56622: {'41': 210},
    56617: {'41': 398, '42': 143, '43': 191},
    56628: {'41': 399, '42': 295, '43': 497},
    56629: {'41': 348, '42': 295, '43': 410},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
assert avisos[56622]['fim'] == '2026-12-07 23:59'
assert avisos[56617]['fim'] == '2026-12-08 23:59'
assert all(avisos[i]['fim'] == '2026-12-09 23:59' for i in (56628, 56629))
assert {'4118402', '4106902'} <= municipios[56622]
assert {'4314902', '4205407', '4106902'} <= municipios[56629]
assert '60-100 km/h' in avisos[56629]['riscos'][0]

inventario = json.loads((AQUI / 'cenas/inventario.json').read_text())
clipes = [x for x in inventario if x['nota'] >= 4]
quadros = [
    sorted(str(p.relative_to(AQUI)) for p in (AQUI / x['usado']).glob('*.jpg'))
    for x in clipes
]
assert all(len(q) >= MIN_QUADROS for q in quadros)
MAX_QUADROS = min(FPS * 3, min(map(len, quadros))) - 1
ALVOS = [em(x['fala'], x['palavra']) for x in clipes]


def dividir(a, b, minimo=0):
    """Particiona em trechos de 2,5 a 3 segundos, em quadros inteiros."""
    n = max(minimo, (b - a + MAX_QUADROS - 1) // MAX_QUADROS)
    if n <= 0 or b - a < n * MIN_QUADROS:
        return []
    cortes = [a + (b - a) * i // n for i in range(n + 1)]
    return list(zip(cortes, cortes[1:]))


def distribuir_cenas():
    fim_quadro = round(FPS * DUR)
    alvo_mapa = round(FPS * (em('f8', 'laranja') - .75))
    capa = FPS * 3
    for tamanho in (132, 120, 90):
        for delta in sorted(range(-35, 36), key=abs):
            a = alvo_mapa + delta
            b = a + tamanho
            esquerda, direita = dividir(capa, a), dividir(b, fim_quadro)
            slots = esquerda + direita
            if esquerda and direita and len(slots) >= len(clipes):
                return capa, a, b, slots
    # Encurtamentos no avatar preservam todas as cenas fortes antes do mapa.
    slots = dividir(capa, fim_quadro, len(clipes))
    if len(slots) >= len(clipes):
        return capa, capa, capa, slots
    raise ValueError(f'{DUR:.2f} s para {len(clipes)} cenas fortes')


capa, mapa_ini, mapa_fim, slots = distribuir_cenas()
CAPA, MAP0, MAP1 = (t / FPS for t in (capa, mapa_ini, mapa_fim))
telas = [{'src': 'capa-dia/abertura.png', 'ini': 0, 'fim': CAPA, 'fade': .14, 'zoom': 0}]
fontes = []


def custo(i, meio):
    clipe = clipes[i]
    alvo = clipe['fala']
    distancia = abs(meio - ALVOS[i])
    # Preserva a atribuição dos registros de fora do Sul na fala correspondente.
    if clipe['video'] == 'v2':
        fora = max(ini(alvo) - meio, meio - fim(alvo), 0)
        distancia += fora * 8
    if alvo == 'f3' and meio < ini('f3') - .4:
        distancia += 12
    return distancia


custos = [[custo(i, (a + b) / (2 * FPS)) for a, b in slots] for i in range(len(clipes))]
linhas, colunas = linear_sum_assignment(custos)
reservas = dict(zip(map(int, colunas), map(int, linhas)))
historico = []
for j, (a, b) in enumerate(slots):
    inicio = a / FPS
    termino = DUR if j == len(slots) - 1 else b / FPS
    meio = (inicio + termino) / 2
    i = reservas.get(j)
    if i is None:
        recente = historico[-4:]
        proximo = reservas.get(j + 1)
        candidatos = [k for k, clipe in enumerate(clipes)
                      if clipe['video'] == 'v1' or ini(clipe['fala']) <= meio < fim(clipe['fala'])]

        if em('f6', 'Paraná') <= meio < fim('f6'):
            candidatos = [k for k in candidatos if clipes[k]['lugar'] in {'PARANÁ', 'PARANAVAÍ · PR'}]
        elif meio < ini('f3') or em('f7', 'Porto') <= meio < ini('f8'):
            candidatos = [k for k in candidatos if clipes[k]['lugar'].endswith('RS')
                          or clipes[k]['lugar'] == 'RIO GRANDE DO SUL']

        def custo_repeticao(k):
            distancia = min(25, custo(k, meio))
            if meio >= ini('f5') and clipes[k]['usado'] in {'cenas/clip-06', 'cenas/clip-09'}:
                distancia -= 8
            if ini('f6') <= meio < fim('f6') and clipes[k]['lugar'] == 'PARANAVAÍ · PR':
                distancia -= 10
            return distancia + 14 * historico.count(k) + 42 * (k in recente or k == proximo)

        i = min(candidatos, key=custo_repeticao)
    historico.append(i)
    clipe = clipes[i]
    telas.append({
        'seq': quadros[i][:b-a], 'fps': FPS, 'ini': inicio, 'fim': termino,
        'fade': .14, 'zoom': .012, 'selo': f"REGISTRO · {clipe['lugar']}",
    })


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

# Municípios sob avisos de quarta, sobre o infravermelho observado nesta segunda.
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
            elif codigo in municipios[56628]:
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
    for aid, cor in [(56628, AMA), (56629, LAR)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    bbox = [-61, -39, -44, -20]
    pintar_municipios(AQUI / 'cenas/avisos-inmet.png', bbox)
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': bbox,
                    'ini': MAP0, 'fim': MAP1, 'fade': .20})
    for nome, codigo, aviso, lon, lat in [
        ('Paranavaí · PR', '4118402', 56629, -52.47, -23.08),
        ('Florianópolis · SC', '4205407', 56629, -48.55, -27.60),
        ('Porto Alegre · RS', '4314902', 56629, -51.23, -30.03),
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
    contador('f1', 'SANTA CRUZ DO SUL · REGISTRO', 80, 'km/h', 'Vento acima de 80 km/h', ate=CAPA + 2.8),
    painel('f2', 'SANTA CRUZ DO SUL · RS', 'Autódromo e lavouras atingidos'),
    painel('f3', 'PARANAVAÍ · PR', 'Carros arrastados pela enxurrada',
           ate=em('f3', 'madrugada')),
    painel('f4', 'PIRACICABA E REGIÃO · SP', 'Ruas e casas inundadas',
           ate=em('f4', 'Niño')),
    painel('f5', 'RS · PREVISÃO', 'Instabilidade chega entre terça e quarta',
           desde=em('f5', 'Entre')),
    contador('f6', 'PARANÁ · ATÉ 23H59', 210, 'municípios', 'Aviso de chuva intensa',
             ate=em('f6', 'Curitiba')),
    contador('f6', 'CURITIBA · TERÇA · PREVISÃO', 3, 'mm', 'Chuva no dia · cerca de 3 mm', ate=ini('f7')),
    contador('f7', 'FLORIANÓPOLIS · TERÇA · PREVISÃO', 27, '°C', 'Temperatura máxima',
             ate=em('f7', '28') - 1),
    contador('f7', 'PORTO ALEGRE · TERÇA · PREVISÃO', 28, '°C', 'Temperatura máxima',
             ate=em('f7', '15') - 1),
    contador('f7', 'PORTO ALEGRE · QUARTA · PREVISÃO', 15, 'mm', 'Chuva no dia · cerca de 15 mm',
             ate=ini('f8')),
    contador('f8', 'QUARTA · AVISO LARANJA', 100, 'km/h', 'Vento de até 100 km/h nas áreas em laranja',
             ate=em('f8', 'sexta') - .5),
    painel('f8', 'SUL · PREVISÃO', 'Risco de cheias a partir de sexta',
           desde=em('f8', 'sexta') - .5),
    painel('f9', 'COMENTA AQUI', 'DE ONDE VOCÊ É?', 'COMO ESTÁ AÍ?'),
]
paineis = sorted((p for p in paineis if p['fim'] > p['ini']), key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])


def fonte(desde, ate, html):
    if ate > desde:
        fontes.append({'ini': desde, 'fim': ate, 'html': html})


meteo = f'<b>Meteorologia · {DATA}</b>'
fonte(CAPA, em('f5', 'Entre'), f'{meteo} · registros')
fonte(em('f5', 'Entre'), ini('f6'), f'{meteo} · previsão de terça e quarta')
fonte(ini('f6'), em('f6', 'Curitiba'), '<b>INMET</b> · aviso de segunda no Paraná')
fonte(em('f6', 'Curitiba'), ini('f8'), '<b>Open-Meteo</b> · previsão diária para as capitais')
fonte(ini('f8'), em('f8', 'sexta') - .5, '<b>INMET</b> · avisos de quarta · amarelo e laranja')
fonte(em('f8', 'sexta') - .5, fim('f8'), f'{meteo} · previsão a partir de sexta')
cta = {'ini': ini('f10'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f10', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "pancadas": "#5ec8ff",
         "tempestade": "#ff8a80", "granizo": "#ff8a80",
         "aviso": "#ffb456", "atencao": "#ffb456", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "santa", "catarina", "parana", "gaucho",
         "piracicaba", "argentina", "paranavai", "curitiba", "alegre", "florianopolis", "cruz", "inemaclub"}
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
    'selo': f'INMET · Open-Meteo{" · NOAA" if SAT and SAT.get("ir") else ""} · {DATA}',
    'camera': camera, 'sat': SAT, 'telas': telas, 'estados': estados, 'alertas': alertas,
    'pinos': pinos, 'imagens': imagens, 'hero': [], 'paineis': paineis, 'cta': cta,
    'fontes': fontes, 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';\n')
print(f'cena.js: {DUR:.2f} s, {len(telas)} telas, {len(clipes)} cenas fortes, mapa {MAP0:.2f}–{MAP1:.2f} s')
