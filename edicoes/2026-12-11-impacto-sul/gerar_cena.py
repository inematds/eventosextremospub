#!/usr/bin/env python3
"""Impacto Sul de 11/12/2026: enxurrada em Major Gersino e avisos no fim de semana."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "11/12/2026"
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
    56666: {'41': 399, '42': 295, '43': 456},
    56658: {'41': 275, '42': 133, '43': 214},
    56668: {'41': 399, '42': 295, '43': 462},
    56675: {'41': 399, '42': 194, '43': 130},
    56671: {'41': 157, '42': 117, '43': 481},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
for ids, dia in [((56666, 56658), 11), ((56668, 56675), 12), ((56671,), 13)]:
    assert all(avisos[i]['fim'] == f'2026-12-{dia:02} 23:59' for i in ids)
assert all(texto in avisos[56675]['riscos'][0] for texto in ('50 e 100 mm/dia', '60-100 km/h'))
assert '4210209' in municipios[56666] & municipios[56668]  # Major Gersino

inventario = json.loads((AQUI / 'cenas/inventario.json').read_text())
clipes = [x for x in inventario if x['nota'] >= 4]
arquivos = {
    x['usado']: sorted(str(p.relative_to(AQUI)) for p in (AQUI / x['usado']).glob('*.jpg'))
    for x in clipes
}
MAX_QUADROS = min(FPS * 3, min(map(len, arquivos.values())))
assert MAX_QUADROS >= MIN_QUADROS
alvos = [em(x['fala'], x['palavra']) for x in clipes]


def dividir(a, b):
    """Particiona em trechos de 2,5 a 3 segundos, em quadros inteiros."""
    n = (b - a + MAX_QUADROS - 1) // MAX_QUADROS
    if n <= 0 or b - a < n * MIN_QUADROS:
        return []
    cortes = [a + (b - a) * i // n for i in range(n + 1)]
    return list(zip(cortes, cortes[1:]))


def distribuir_cenas():
    fim_quadro = round(FPS * DUR)
    alvo_mapa = round(FPS * ini('f4'))
    for capa in (90, 84, 78):
        for tamanho in (132, 120):
            for delta in sorted(range(-36, 37), key=abs):
                a = alvo_mapa + delta
                b = a + tamanho
                esquerda, direita = dividir(capa, a), dividir(b, fim_quadro)
                if esquerda and direita and len(esquerda + direita) >= len(clipes):
                    return capa, a, b, esquerda + direita
    # Se a locução encurtar, reserva os registros antes de abrir espaço para o mapa.
    for capa in (90, 84, 78):
        slots = dividir(capa, fim_quadro)
        if len(slots) >= len(clipes):
            return capa, capa, capa, slots
    raise ValueError(f'{DUR:.2f} s para {len(clipes)} cenas fortes')


capa, mapa_ini, mapa_fim, slots = distribuir_cenas()
CAPA, MAP0, MAP1 = (t / FPS for t in (capa, mapa_ini, mapa_fim))
telas = [{'src': 'capa-dia/abertura.png', 'ini': 0, 'fim': CAPA, 'fade': 0, 'zoom': 0}]
fontes = []
if len(slots) > len(clipes):
    vento = em('f6', '100') * FPS
    slot_vento = next(((a, b) for a, b in slots if a <= vento < b), None)
    if slot_vento and slot_vento != slots[-1]:
        a, b = slot_vento
        slots.remove(slot_vento)
        telas.append({'src': 'ilustracoes/vento.png', 'ini': a / FPS,
                      'fim': b / FPS, 'selo': 'ILUSTRAÇÃO · PREVISÃO', 'fade': .14, 'zoom': .035})
centros = [(a + b) / (2 * FPS) for a, b in slots]
linhas, colunas = linear_sum_assignment([[(t - alvo) ** 2 for t in centros] for alvo in alvos])
assert len(linhas) == len(clipes)
reservas = dict(zip(map(int, colunas), map(int, linhas)))
historico = []
repeticoes = Counter()
for j, (a, b) in enumerate(slots):
    i = reservas.get(j)
    if i is None:
        recente = historico[-3:]
        proximo = reservas.get(j + 1)

        def custo_repeticao(k):
            consecutivo = (historico and k == historico[-1]) or k == proximo
            return (min(10, abs(alvos[k] - centros[j])) + repeticoes[k] * 9
                    + 18 * (k in recente) + 100 * consecutivo)

        i = min(range(len(clipes)), key=custo_repeticao)
    clipe = clipes[i]
    quadros = arquivos[clipe['usado']]
    margem = len(quadros) - (b - a)
    primeiro = margem if repeticoes[i] % 2 else 0
    repeticoes[i] += 1
    historico.append(i)
    telas.append({
        'seq': quadros[primeiro:primeiro + b-a], 'fps': FPS,
        'ini': a / FPS, 'fim': DUR if j == len(slots) - 1 else b / FPS,
        'fade': .14, 'zoom': .012, 'selo': 'REGISTRO · MAJOR GERSINO · SC',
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

# Áreas em aviso no sábado e infravermelho observado na sexta.
SUL = {'lon': -52.4, 'lat': -27.75 if CANTO else -27.9, 'zoom': 5.85, 'pitch': 0, 'bearing': 0}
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

    laranja = municipios[56675]
    for uf in ('41', '42', '43'):
        malha = json.loads((AQUI.parents[1] / 'geo' / f'mun{uf}.json').read_text())
        for f in malha['features']:
            codigo = str(f['properties']['id'])
            if codigo in laranja:
                cor = (*LAR, 133)
            elif codigo in municipios[56668]:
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
    for aid, cor in [(56668, AMA), (56675, LAR)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    bbox = [-61, -39, -44, -20]
    pintar_municipios(AQUI / 'cenas/avisos-inmet.png', bbox)
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': bbox,
                    'ini': MAP0, 'fim': MAP1, 'fade': .16})
    for nome, codigo, aviso, lon, lat, haste in [
        ('Umuarama · PR', '4128104', 56675, -53.31, -23.77, 50),
        ('Cascavel · PR', '4104808', 56675, -53.46, -24.96, 28),
        ('Francisco Beltrão · PR', '4108403', 56675, -53.06, -26.08, 32),
        ('Major Gersino · SC', '4210209', 56668, -49.00, -27.42, 28),
        ('Erechim · RS', '4307005', 56675, -52.27, -27.63, 22),
    ]:
        assert codigo in municipios[aviso], codigo
        pinos.append({
            'nome': nome, 'lon': lon, 'lat': lat, 'h': haste, 'ini': MAP0, 'fim': MAP1,
            'sub': 'Enxurrada nesta sexta' if codigo == '4210209' else '',
        })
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
                     'rotulo': f'Satélite · infravermelho · {locais[0]}–{locais[-1]} BRT'}


def painel(fid, titulo, *linhas, desde=None, ate=None):
    inicio = ini(fid) if desde is None else desde
    return {'ini': inicio, 'fim': fim(fid) if ate is None else ate, 'k': titulo,
            'itens': [{'t': inicio+.14*i, 'txt': txt} for i, txt in enumerate(linhas)]}


def contador(fid, titulo, valor, unid, detalhe, desde=None, ate=None):
    a = em(fid, str(valor)) - 1.0
    return {'ini': max(1 / FPS, a, desde or 0), 'fim': fim(fid) if ate is None else ate, 'k': titulo, 'l': detalhe,
            'contador': {'de': 0, 'ate': valor, 'ini': a, 'dur': 1.0, 'cor': '#FACC15', 'unid': unid}}


paineis = [
    painel('f1', 'MAJOR GERSINO · SC', 'Enxurrada nesta sexta', desde=CAPA),
    painel('f2', 'MAJOR GERSINO · REGISTRO', 'Ruas e casas alagadas', 'Danos na área rural'),
    painel('f3', 'LESTE DE SC · PREVISÃO', 'Mais chuva nesta noite', desde=em('f3', 'chuva', 2)),
    contador('f4', 'SÁBADO · PREVISÃO INMET', 100, 'mm', 'Até 100 mm no dia nas áreas do aviso'),
    painel('f5', 'PARANÁ · PREVISÃO', 'Oeste, sudoeste e noroeste'),
    contador('f5', 'PARANÁ · SÁBADO', 399, 'municípios', 'Aviso laranja de tempestade'),
    contador('f6', 'SANTA CATARINA · SÁBADO', 194, 'municípios', 'Aviso laranja de tempestade'),
    contador('f6', 'SÁBADO · PREVISÃO INMET', 100, 'km/h', 'Ventos de até 100 km/h nas áreas do aviso'),
    painel('f7', 'RIO GRANDE DO SUL · DOMINGO', 'Aviso laranja se amplia'),
    contador('f7', 'RIO GRANDE DO SUL · SÁBADO', 130, 'municípios', 'Aviso laranja de tempestade'),
    contador('f7', 'RIO GRANDE DO SUL · DOMINGO', 481, 'municípios', 'Pico do alcance do aviso laranja no RS',
             desde=min(em('f7', '130') + .38, em('f7', '481') - .12)),
    painel('f8', '', 'COMO ESTÁ O CLIMA', 'NA SUA CIDADE?'),
]
if MAP1 > MAP0:
    paineis.append(painel('f4', 'SÁBADO · AVISOS DO INMET', 'Amarelo e laranja: tempestade',
                          desde=MAP0, ate=MAP1))
paineis = sorted((p for p in paineis if p['fim'] > p['ini']), key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])


def fonte(desde, ate, html):
    if ate > desde:
        fontes.append({'ini': desde, 'fim': ate, 'html': html})


meteo = f'<b>Meteorologia · {DATA}</b>'
fonte(CAPA, min(ini('f4'), MAP0) if MAP1 > MAP0 else ini('f4'), meteo)
inmet = '<b>INMET</b> · previsão para sábado, 12/12'
if MAP1 > MAP0:
    fonte(ini('f4'), MAP0, inmet)
    fonte(MAP0, MAP1, '<b>INMET</b> · avisos de sábado · <b>NOAA / GOES-19</b>')
    fonte(MAP1, ini('f7'), inmet)
else:
    fonte(ini('f4'), ini('f7'), inmet)
fonte(ini('f7'), em('f7', '481'), '<b>INMET</b> · avisos de sábado e domingo')
fonte(em('f7', '481'), fim('f7'), '<b>INMET</b> · aviso de domingo, 13/12')
cta = {'ini': ini('f9'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f9', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "pancadas": "#5ec8ff",
         "tempestade": "#ff8a80", "granizo": "#ff8a80",
         "aviso": "#ffb456", "atencao": "#ffb456", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "santa", "catarina", "parana", "gaucho",
         "major", "gersino", "florianopolis", "noroeste", "sudoeste", "inemaclub"}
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
print(f'cena.js: {DUR:.2f} s, {len(telas)} telas, {len(clipes)} cenas fortes, mapa {MAP0:.2f}–{MAP1:.2f} s')
