#!/usr/bin/env python3
"""Impacto Sul de 09/12/2026: enxurrada em Ivaté, temporal no oeste gaúcho e avisos no Sul."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "09/12/2026"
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
    56637: {'41': 399, '42': 295, '43': 497},
    56646: {'41': 389, '42': 295, '43': 421},
    56647: {'43': 77},
    56654: {'41': 384, '42': 2},
    56655: {'43': 192, '42': 52},
    56658: {'41': 275, '42': 133, '43': 214},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
for ids, dia in [((56637, 56646, 56647), 9), ((56654, 56655), 10), ((56658,), 11)]:
    assert all(avisos[i]['fim'] == f'2026-12-{dia:02} 23:59' for i in ids)
assert '60-100 km/h' in avisos[56647]['riscos'][0]
assert '4205407' in municipios[56655]  # Florianópolis
assert '4111555' in municipios[56654]  # Ivaté

inventario = json.loads((AQUI / 'cenas/inventario.json').read_text())
clipes = [x for x in inventario if x['nota'] >= 4]
arquivos = {}
for clipe in clipes:
    for caminho in [clipe['usado'], *clipe.get('alternativas', [])]:
        arquivos[caminho] = sorted(str(p.relative_to(AQUI)) for p in (AQUI / caminho).glob('*.jpg'))
assert all(len(q) >= MIN_QUADROS for q in arquivos.values())
MAX_QUADROS = min(FPS * 3, min(map(len, arquivos.values())))
alvos = [em(x['fala'], x['palavra']) for x in clipes]
assuncao = {i for i, clipe in enumerate(clipes) if clipe['lugar'] == 'ASSUNÇÃO · PARAGUAI'}
ivate = {i for i, clipe in enumerate(clipes) if clipe['lugar'] == 'IVATÉ · PR'}


def dividir(a, b, minimo=0):
    """Particiona em trechos de 2,5 a 3 segundos, em quadros inteiros."""
    n = max(minimo, (b - a + MAX_QUADROS - 1) // MAX_QUADROS)
    if n <= 0 or b - a < n * MIN_QUADROS:
        return []
    cortes = [a + (b - a) * i // n for i in range(n + 1)]
    return list(zip(cortes, cortes[1:]))


def distribuir_cenas():
    fim_quadro = round(FPS * DUR)
    alvo_mapa = round(FPS * (em('f5', 'ciclone') - .65))
    capa = FPS * 3
    if fim_quadro - capa < len(clipes) * MIN_QUADROS:
        raise ValueError(f'{DUR:.2f} s para {len(clipes)} cenas fortes')
    for tamanho in (132, 120, 90):
        for delta in sorted(range(-45, 46), key=abs):
            a = alvo_mapa + delta
            b = a + tamanho
            # Havendo espaço, reserva uma troca extra para a nuvem na entrada da previsão.
            preferido = len(clipes) if a - capa >= len(clipes) * MIN_QUADROS else 0
            esquerda, direita = dividir(capa, a, preferido), dividir(b, fim_quadro)
            slots = esquerda + direita
            antes_mapa = len(ivate) + len(assuncao) + 2
            if len(esquerda) >= antes_mapa and direita and len(slots) >= len(clipes):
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
custos = []
for i, alvo in enumerate(alvos):
    linha = []
    for meio in centros:
        custo = (meio - alvo) ** 2
        if i in assuncao:
            # Mantém os registros do Paraguai junto da fala que identifica o país.
            distancia = max(ini('f4') - meio, meio - fim('f4'), 0)
            custo += 50 * distancia
        linha.append(custo)
    custos.append(linha)
linhas, colunas = linear_sum_assignment(custos)
assert len(linhas) == len(clipes)
reservas = dict(zip(map(int, colunas), map(int, linhas)))
historico = []
repeticoes = Counter()
sul_br = [i for i in range(len(clipes)) if i not in assuncao]
temporais = [i for i in sul_br if i not in ivate]
for j, (a, b) in enumerate(slots):
    meio = centros[j]
    i = reservas.get(j)
    if i is None:
        recente = historico[-2:]
        proximo = reservas.get(j + 1)
        if meio < ini('f3') or ini('f8') <= meio < fim('f8'):
            candidatos = sorted(ivate)
        elif ini('f4') <= meio < fim('f4'):
            candidatos = sorted(assuncao)
        elif meio < ini('f8'):
            candidatos = temporais
        else:
            candidatos = sul_br

        def custo_repeticao(k):
            consecutivo = (historico and k == historico[-1]) or k == proximo
            return (min(12, abs(alvos[k] - meio)) + repeticoes[k] * 7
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
    tela['selo'] = f'REGISTRO · {lugar}' if lugar else 'REGISTRO DE TEMPESTADE'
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

# Áreas em aviso na quarta e infravermelho observado no mesmo dia.
SUL = {'lon': -52.7, 'lat': -27.55 if CANTO else -28.0, 'zoom': 5.78, 'pitch': 0, 'bearing': 0}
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

    laranja = municipios[56646] | municipios[56647]
    for uf in ('41', '42', '43'):
        malha = json.loads((AQUI.parents[1] / 'geo' / f'mun{uf}.json').read_text())
        for f in malha['features']:
            codigo = str(f['properties']['id'])
            if codigo in laranja:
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
    for aid, cor in [(56637, AMA), (56646, LAR), (56647, LAR)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    bbox = [-61, -39, -44, -20]
    pintar_municipios(AQUI / 'cenas/avisos-inmet.png', bbox)
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': bbox,
                    'ini': MAP0, 'fim': MAP1, 'fade': .20})
    for nome, codigo, aviso, lon, lat, haste in [
        ('Ivaté · PR', '4111555', 56646, -53.37, -23.41, 24),
        ('São Borja · RS', '4318002', 56647, -56.00, -28.66, 24),
        ('Uruguaiana · RS', '4322400', 56647, -57.09, -29.76, 24),
        ('Santa Maria · RS', '4316907', 56647, -53.81, -29.68, 68),
        ('Florianópolis · SC', '4205407', 56646, -48.55, -27.59, 24),
    ]:
        assert codigo in municipios[aviso], codigo
        pinos.append({'nome': nome, 'lon': lon, 'lat': lat, 'h': haste, 'ini': MAP0, 'fim': MAP1})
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


def contador(fid, titulo, valor, unid, detalhe, ate=None):
    a = em(fid, str(valor)) - 1.0
    return {'ini': max(1 / FPS, a), 'fim': fim(fid) if ate is None else ate, 'k': titulo, 'l': detalhe,
            'contador': {'de': 0, 'ate': valor, 'ini': a, 'dur': 1.0, 'cor': '#FACC15', 'unid': unid}}


paineis = [
    painel('f1', 'IVATÉ · PR · REGISTRO', '1 desaparecido nesta quarta', desde=CAPA),
    painel('f2', 'IVATÉ · PR · REGISTRO', 'Ponte arrastada', 'Rodovia danificada'),
    painel('f3', 'OESTE DO RS · REGISTRO', 'Uruguaiana e São Borja', 'Chuva forte'),
    painel('f3', 'URUGUAIANA · RS · REGISTRO', 'Postes e cabos caíram', 'Casas destelhadas',
           desde=em('f3', 'postes')),
    contador('f4', 'ASSUNÇÃO · PARAGUAI · REGISTRO', 10, 'vítimas', 'Tempestade da noite passada'),
    contador('f4', 'ASSUNÇÃO · PARAGUAI · REGISTRO', 120, 'km/h', 'Vento passou de 120 km/h'),
    painel('f6', 'RS, SC E PR · AVISO LARANJA', 'Até 23h59 desta quarta'),
    contador('f6', 'SANTA MARIA · RS · PREVISÃO', 100, 'km/h', 'Rajadas podem chegar a 100 km/h nesta noite'),
    contador('f7', 'RIO GRANDE DO SUL · QUINTA', 192, 'municípios', 'Previsão · aviso laranja de vendaval'),
    contador('f7', 'SANTA CATARINA · QUINTA', 52, 'municípios', 'Previsão · vendaval inclui Florianópolis'),
    contador('f8', 'PARANÁ · QUINTA · PREVISÃO', 384, 'municípios', 'Aviso laranja de tempestade · inclui Ivaté'),
    painel('f9', 'SEXTA · PREVISÃO', 'Aviso laranja de tempestade', 'Áreas de RS, SC e PR'),
    painel('f10', '', 'COMO ESTÁ O CLIMA', 'NA SUA CIDADE?'),
]
if MAP1 > MAP0:
    paineis.append(painel('f5', 'LITORAL DO RS E URUGUAI · PREVISÃO',
                          'Ciclone em formação', desde=MAP1))
else:
    paineis.append(painel('f5', 'LITORAL DO RS E URUGUAI · PREVISÃO',
                          'Ciclone em formação', desde=em('f5', 'ciclone')))
paineis = sorted((p for p in paineis if p['fim'] > p['ini']), key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])


def fonte(desde, ate, html):
    if ate > desde:
        fontes.append({'ini': desde, 'fim': ate, 'html': html})


meteo = f'<b>Meteorologia · {DATA}</b>'
fonte(CAPA, ini('f5'), meteo)
if MAP1 > MAP0:
    fonte(ini('f5'), MAP0, f'{meteo} · previsão')
    fonte(MAP0, MAP1, '<b>INMET</b> · avisos de quarta até 23h59 · <b>NOAA / GOES-19</b>')
    fonte(MAP1, ini('f6'), f'{meteo} · previsão')
else:
    fonte(ini('f5'), ini('f6'), f'{meteo} · previsão')
fonte(ini('f6'), ini('f7'), '<b>INMET</b> · aviso de quarta até 23h59')
fonte(ini('f7'), ini('f9'), '<b>INMET</b> · avisos de quinta · 10/12')
fonte(ini('f9'), fim('f9'), '<b>INMET</b> · aviso de sexta · 11/12')
cta = {'ini': ini('f11'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f11', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "pancadas": "#5ec8ff",
         "tempestade": "#ff8a80", "granizo": "#ff8a80",
         "aviso": "#ffb456", "atencao": "#ffb456", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "santa", "catarina", "parana", "gaucho",
         "ivate", "uruguaiana", "borja", "assuncao", "paraguai", "florianopolis", "maria", "inemaclub"}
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
    'selo': f'INMET{" · NOAA" if SAT and SAT.get("ir") else ""} · {DATA}',
    'camera': camera, 'sat': SAT, 'telas': telas, 'estados': estados, 'alertas': alertas,
    'pinos': pinos, 'imagens': imagens, 'hero': [], 'paineis': paineis, 'cta': cta,
    'fontes': fontes, 'legenda': legenda,
}
(AQUI / 'cena.js').write_text('window.CENA=' + json.dumps(C, ensure_ascii=False) + ';\n')
print(f'cena.js: {DUR:.2f} s, {len(telas)} telas, {len(clipes)} cenas fortes, mapa {MAP0:.2f}–{MAP1:.2f} s')
