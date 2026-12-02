#!/usr/bin/env python3
"""Impacto Sul de 01/12/2026: chuva no oeste gaúcho e alerta de avanço pelo Sul."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "01/12/2026"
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
    56562: {'41': 65, '42': 130, '43': 497},
    56563: {'41': 399, '42': 275, '43': 75},
    56567: {'42': 31, '43': 401},
    56568: {'41': 305},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
assert avisos[56562]['fim'] == '2026-12-01 23:59'
assert avisos[56567]['fim'] == '2026-12-02 08:00'
assert 'até 50 mm/dia' in avisos[56563]['riscos'][0]
assert '30 e 60 mm/h' in avisos[56568]['riscos'][0]

inventario = json.loads((AQUI / 'cenas/inventario.json').read_text())
clipes = [x for x in inventario if 'trecho' in x and x['nota'] >= 4]
fortes = {x['usado'] for x in inventario if x['nota'] >= 4}
assert fortes == {x['usado'] for x in clipes}
quadros = [
    sorted(str(p.relative_to(AQUI)) for p in (AQUI / x['usado']).glob('*.jpg'))
    for x in clipes
]
assert all(len(q) >= MIN_QUADROS for q in quadros)
MAX_QUADROS = min(FPS * 3, min(map(len, quadros))) - 1
ALVOS = [em(x['fala'], x['palavra']) for x in clipes]


def dividir(a, b, minimo=0):
    """Particiona em trechos entre 2,5 e 3 segundos, sem sobras na emenda."""
    n = max(minimo, (b - a + MAX_QUADROS - 1) // MAX_QUADROS)
    if n <= 0 or b - a < n * MIN_QUADROS:
        return []
    cortes = [a + (b-a) * i // n for i in range(n+1)]
    return list(zip(cortes, cortes[1:]))


def distribuir_cenas():
    fim_quadro = round(FPS * DUR)
    alvo_mapa = round(FPS * (em('f4', 'Rio') - .3))
    capa = FPS * 3
    limite_mapa = round(FPS * (em('f4', '401') - 1.0))
    for tamanho in (132, 90):
        for delta in sorted(range(-45, 46), key=abs):
            a = alvo_mapa + delta
            b = a + tamanho
            if b > limite_mapa:
                continue
            esquerda, direita = dividir(capa, a), dividir(b, fim_quadro)
            slots = esquerda + direita
            if esquerda and direita and len(slots) >= len(fortes):
                return capa, a, b, slots
    # O avatar pode encurtar a introdução ao mapa. Nesse caso, preserva os clipes.
    slots = dividir(capa, fim_quadro, len(fortes))
    if len(slots) >= len(fortes):
        return capa, capa, capa, slots
    raise ValueError(f'{DUR:.2f} s para {len(fortes)} cenas fortes')


capa, mapa_ini, mapa_fim, slots = distribuir_cenas()
CAPA, MAP0, MAP1 = (t / FPS for t in (capa, mapa_ini, mapa_fim))
telas = [{'src': 'capa-dia/abertura.png', 'ini': 0, 'fim': CAPA, 'fade': 0, 'zoom': 0}]
fontes = []
def custo(i, meio):
    clipe = clipes[i]
    distancia = abs(meio - ALVOS[i])
    if clipe['usado'].endswith('02') and not ini('f3') - 1 <= meio <= fim('f3') + 1:
        return distancia + 90
    return distancia


custos = [[custo(i, (a+b)/(2*FPS)) for a, b in slots] for i in range(len(fortes))]
linhas, colunas = linear_sum_assignment(custos)
reservas = dict(zip(map(int, colunas), map(int, linhas)))
historico = []
for j, (a, b) in enumerate(slots):
    inicio = a/FPS
    termino = DUR if j == len(slots)-1 else b/FPS
    i = reservas.get(j)
    if i is None:
        meio = (inicio + termino)/2
        recente = historico[-4:]
        proximo = reservas.get(j+1)
        def custo_repeticao(k):
            distancia = custo(k, meio)
            return (
                min(24, distancia) + 18*historico.count(k) + 48*(k in recente or k == proximo)
                + 8*bool(historico and clipes[k]['grupo'] == clipes[historico[-1]]['grupo'])
            )

        candidatos = [k for k, clipe in enumerate(clipes) if not clipe['usado'].endswith('02')]
        i = min(candidatos, key=custo_repeticao)
    historico.append(i)
    tela = {'seq': quadros[i][:b-a], 'fps': FPS, 'ini': inicio, 'fim': termino,
            'fade': .14, 'zoom': .015}
    if clipes[i]['usado'].endswith('02'):
        tela['selo'] = 'GRANIZO · ARGENTINA'
    elif inicio >= ini('f4'):
        tela['selo'] = 'REGISTRO DE TERÇA'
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

# O mapa combina os avisos da madrugada de quarta com uma passagem observada no IR.
SUL = {'lon': -52.55, 'lat': -26.05 if CANTO else -27.6, 'zoom': 6.02, 'pitch': 0, 'bearing': 0}
camera = [{'t': 0, **SUL}, {'t': DUR, **SUL}]
SAT, estados, alertas, pinos, imagens = None, [], [], [], []
if MAP1 > MAP0:
    estados = [{'id': uf, 'ini': MAP0, 'fim': MAP1, 'ufs': [uf], 'cor': AMA, 'alfa': .13}
               for uf in ('RS', 'SC', 'PR')]
    for aid, cor in [(56563, AMA), (56567, LAR), (56568, LAR)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    # GEO=geo-br.js tem só estados. A imagem usa os mesmos ids sobre a malha municipal.
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': [-61, -39, -44, -20],
                    'ini': MAP0, 'fim': MAP1, 'fade': .17})
    for nome, codigo, aviso, lon, lat in [
        ('São Borja / RS', '4318002', 56567, -56.00, -28.66),
        ('Chapecó / SC', '4204202', 56563, -52.618, -27.097),
        ('Cascavel / PR', '4104808', 56568, -53.455, -24.956),
    ]:
        assert codigo in municipios[aviso], codigo
        pinos.append({'nome': nome, 'lon': lon, 'lat': lat, 'h': 24, 'ini': MAP0, 'fim': MAP1})
    web = AQUI / 'sat/web'
    SAT = {'base': suavizar_borda(web / 'geocolor.jpg'), 'bbox': [-76, -35, -33, 7], 'tint': [135, 150, 164],
           'fundo': {'src': 'sat/web/mundo.jpg', 'bbox': [-180, -60, 180, 75], 'tint': [135, 150, 164]}}
    if MAP1 - MAP0 >= 4:
        horas = json.loads((AQUI / 'sat/web/ir_tempos.json').read_text())
        quadros_ir = []
        for i in range(max(0, len(horas)-10), len(horas)):
            src = web / f'ir{i:02}.jpg'
            with Image.open(src) as img:
                contraste = ImageStat.Stat(img.convert('L').resize((128, 128))).stddev[0]
            if contraste >= 3:
                quadros_ir.append((i, src))
        quadros_ir = quadros_ir[-8:]
        assert len(quadros_ir) >= 2
        indices = [i for i, _ in quadros_ir]
        locais = [datetime.fromisoformat(horas[i]).astimezone(timezone(timedelta(hours=-3))).strftime('%H:%M')
                  for i in indices]
        SAT['ir'] = {'frames': [suavizar_borda(src, infravermelho=True) for _, src in quadros_ir], 'tempos': locais,
                     'ini': MAP0, 'fim': MAP1, 'dur': MAP1-MAP0, 'alfa': .76,
                     'rotulo': f'Satélite · infravermelho · {locais[0]}–{locais[-1]}'}


def painel(fid, titulo, *linhas, desde=None, ate=None):
    inicio = ini(fid) if desde is None else desde
    return {'ini': inicio, 'fim': fim(fid) if ate is None else ate, 'k': titulo,
            'itens': [{'t': inicio+.14*i, 'txt': txt} for i, txt in enumerate(linhas)]}


def contador(fid, titulo, valor, unid, detalhe, ate=None):
    a = em(fid, str(valor)) - 1.0
    return {'ini': a, 'fim': fim(fid) if ate is None else ate, 'k': titulo, 'l': detalhe,
            'contador': {'de': 0, 'ate': valor, 'ini': a, 'dur': 1.0, 'cor': '#FACC15', 'unid': unid}}


paineis = [
    painel('f2', 'REGISTRO · OESTE GAÚCHO', 'São Borja · Uruguaiana · Boçoroca'),
    painel('f3', 'TEMPORAL NA FRONTEIRA', 'Instabilidade veio da Argentina',
           ate=em('f3', 'fronteira')),
    painel('f3', 'REGISTRO · ARGENTINA', 'Granizo entre a noite e a madrugada',
           desde=em('f3', 'fronteira')),
    painel('f4', 'RS · NESTA NOITE · PREVISÃO', 'Chuva avança pelo estado',
           ate=MAP0 if MAP1 > MAP0 else em('f4', '401') - 1),
    contador('f4', 'RS · MADRUGADA · AVISO LARANJA', 401, 'municípios', 'Aviso do INMET até as 8h de quarta'),
    painel('f5', 'SC · QUARTA · PREVISÃO', 'Chapecó em aviso amarelo', ate=em('f5', '50') - 1),
    contador('f5', 'SC · QUARTA · PREVISÃO', 50, 'mm no dia', 'Até esse volume na área em aviso amarelo'),
    painel('f6', 'PR · QUARTA · PREVISÃO', 'Cascavel em aviso laranja', ate=em('f6', '60') - 1),
    contador('f6', 'PR · QUARTA · PREVISÃO', 60, 'mm em 1 hora', 'Até esse volume na área em aviso laranja'),
    painel('f7', 'SUL · PREVISÃO', 'Instabilidade até a tarde de quarta',
           'Temperatura cai um pouco na quinta'),
    painel('f8', 'COMENTA AQUI', 'DE ONDE VOCÊ É?', 'COMO ESTÁ AÍ?'),
]
paineis = sorted((p for p in paineis if p['fim'] > p['ini']), key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])


def fonte(desde, ate, html):
    if ate > desde:
        fontes.append({'ini': desde, 'fim': ate, 'html': html})


meteo = f'<b>Meteorologia · {DATA}</b>'
premapa = MAP0 if MAP1 > MAP0 else em('f4', '401') - 1
fonte(CAPA, ini('f4'), f'{meteo} · registro desta terça')
fonte(ini('f4'), premapa, f'{meteo} · previsão para esta noite')
if MAP1 > MAP0:
    fonte(MAP0, MAP1, '<b>INMET · quarta, 00h–08h</b> · avisos amarelo e laranja')
fonte(MAP1 if MAP1 > MAP0 else premapa, ini('f7'), '<b>INMET</b> · avisos para quarta-feira')
fonte(ini('f7'), fim('f7'), f'{meteo} · previsão para quarta e quinta')
cta = {'ini': ini('f9'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f9', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "pancadas": "#5ec8ff",
         "tempestade": "#ff8a80", "granizo": "#ff8a80",
         "aviso": "#ffb456", "atencao": "#ffb456", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "santa", "catarina", "parana", "gaucho",
         "argentina", "chapeco", "cascavel", "bocoroca", "uruguaiana", "borja", "inemaclub"}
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
for a, b in zip(legenda, legenda[1:]):
    a['fim'] = b['ini']


C = {
    'layout': 'canto' if CANTO else 'avatar' if AVATAR else 'cheio',
    'padding_baixo': 640 if CANTO else 820, 'padding_topo': 180,
    'duracao': DUR, 'marca': 'INEMA · IMPACTO SUL',
    'selo': f'INMET{" · NOAA" if SAT and SAT.get("ir") else ""} · {DATA}',
    'camera': camera, 'sat': SAT, 'telas': telas, 'estados': estados, 'alertas': alertas,
    'pinos': pinos, 'imagens': imagens, 'hero': [], 'paineis': paineis, 'cta': cta,
    'fontes': fontes, 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';\n')
print(f'cena.js: {DUR:.2f} s, {len(telas)} telas, {len(fortes)} cenas fortes, mapa {MAP0:.2f}–{MAP1:.2f} s')
