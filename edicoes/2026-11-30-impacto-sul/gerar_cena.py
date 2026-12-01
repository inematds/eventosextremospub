#!/usr/bin/env python3
"""Impacto Sul de 30/11/2026: granizo, supercélula e aviso de vento."""
import os
import difflib, json, re, subprocess, sys, unicodedata
from collections import Counter
from scipy.optimize import linear_sum_assignment
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

AQUI = Path(__file__).resolve().parent
DATA = "30/11/2026"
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
    56547: {'41': 399, '42': 295, '43': 446},
    56545: {'41': 399, '42': 295, '43': 497},
    56552: {'41': 141, '42': 210, '43': 389},
    56554: {'41': 399, '42': 295, '43': 497},
}
municipios = {
    aid: {c for c in avisos[aid]['geocodes'].split(',') if c[:2] in {'41', '42', '43'}}
    for aid in contagens
}
for aid, esperado in contagens.items():
    assert Counter(c[:2] for c in municipios[aid]) == esperado, aid
assert avisos[56547]['fim'] == '2026-11-30 23:59'
assert '40-60 km/h' in avisos[56547]['riscos'][0]
assert avisos[56552]['inicio'] == '2026-12-01 09:07'
assert '60-100 km/h' in avisos[56552]['riscos'][0]
assert avisos[56554]['inicio'] == '2026-12-02 09:15'
assert 'até 50 mm/dia' in avisos[56554]['riscos'][0]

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
    alvo_mapa = round(FPS * (em('f6', 'Terça') - .2))
    for tamanho in (126, 90, 0):
        # A capa segura a manchete. Se o avatar acelerar, o mapa cede primeiro.
        for capa in range(90, 76, -1):
            if not tamanho:
                slots = dividir(capa, fim_quadro, len(fortes))
                if len(slots) >= len(fortes):
                    return capa, capa, capa, slots
                continue
            for delta in sorted(range(-37, 38), key=abs):
                a = alvo_mapa + delta
                b = a + tamanho
                esquerda, direita = dividir(capa, a), dividir(b, fim_quadro)
                slots = esquerda + direita
                if esquerda and direita and len(slots) >= len(fortes):
                    return capa, a, b, slots
    raise ValueError(f'{DUR:.2f} s para {len(fortes)} cenas fortes')


capa, mapa_ini, mapa_fim, slots = distribuir_cenas()
CAPA, MAP0, MAP1 = (t / FPS for t in (capa, mapa_ini, mapa_fim))
telas = [{'src': 'capa-dia/abertura.png', 'ini': 0, 'fim': CAPA, 'fade': 0, 'zoom': 0}]
fontes = []
limite_pr = max(ini('f3') + .3, em('f3', 'Paranavaí') - .5)
regioes = {'SC': {13, 14, 18, 19}, 'RS': {3, 4, 12, 20, 21}, 'PR': {7, 9, 10, 11}}
destaques = {'SC': {18, 19}, 'RS': {12, 20, 21}, 'PR': {9, 10}}
trechos_registro = [('SC', ini('f2') - .35, ini('f3') - .35), ('RS', ini('f3') - .35, limite_pr),
                    ('PR', limite_pr, fim('f3'))]


def custo(i, meio):
    n_clipe = int(clipes[i]['usado'].rsplit('-', 1)[1])
    uf = next((uf for uf, a, b in trechos_registro if a <= meio < b), None)
    distancia = abs(meio - ALVOS[i])
    if uf and n_clipe not in regioes[uf]:
        return distancia + 60
    return distancia - (10 if uf and n_clipe in destaques[uf] else 0)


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
                min(22, distancia) + (40 if distancia >= 60 else 0) + 19*historico.count(k)
                + 50*(k in recente or k == proximo)
                + 8*bool(historico and clipes[k]['grupo'] == clipes[historico[-1]]['grupo'])
            )

        i = min(range(len(clipes)), key=custo_repeticao)
    historico.append(i)
    telas.append({'seq': quadros[i][:b-a], 'fps': FPS, 'ini': inicio, 'fim': termino,
                  'fade': .14, 'zoom': .015})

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

# O mapa fixo mostra os municípios nos avisos de terça. O IR é observado.
SUL = {'lon': -52.55, 'lat': -26.05 if CANTO else -27.6, 'zoom': 6.02, 'pitch': 0, 'bearing': 0}
camera = [{'t': 0, **SUL}, {'t': DUR, **SUL}]
SAT, estados, alertas, pinos, imagens = None, [], [], [], []
if MAP1 > MAP0:
    estados = [{'id': uf, 'ini': MAP0, 'fim': MAP1, 'ufs': [uf], 'cor': AMA, 'alfa': .13}
               for uf in ('RS', 'SC', 'PR')]
    for aid, cor in [(56545, AMA), (56552, LAR)]:
        alertas.append({'id': aid, 'ini': MAP0, 'fim': MAP1, 'ids': sorted(municipios[aid]),
                        'cor': cor, 'alfa': .50, 'varredura': 0})
    # GEO=geo-br.js tem só estados. A imagem usa os mesmos ids sobre a malha municipal.
    imagens.append({'src': 'cenas/avisos-inmet.png', 'bbox': [-61, -39, -44, -20],
                    'ini': MAP0, 'fim': MAP1, 'fade': .17})
    for nome, codigo, lon, lat in [
        ('Caxias do Sul / RS', '4305108', -51.179, -29.168),
        ('Chapecó / SC', '4204202', -52.618, -27.097),
        ('Cascavel / PR', '4104808', -53.455, -24.956),
    ]:
        assert codigo in municipios[56552], codigo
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


troca_pr = limite_pr
vento_noite = em('f5', '60') - 1
troca_pr_aviso = em('f7', '141') - 1
paineis = [
    painel('f1', 'RS · AMANHÃ · PREVISÃO', 'Rajadas de até 100 km/h', 'Nas áreas em aviso laranja', desde=CAPA),
    painel('f2', 'REGISTRO · SANTA CATARINA', 'Serra do Rio do Rastro', 'Granizo na rodovia', ate=fim('f2') - 1.4),
    painel('f3', 'REGISTRO · RIO GRANDE DO SUL', 'Granizo da serra ao norte', ate=troca_pr),
    painel('f3', 'REGISTRO · PARANÁ', 'Supercélula em Paranavaí', desde=troca_pr),
    contador('f4', 'O QUE ALIMENTOU O TEMPORAL', 48, 'horas', 'Aquecimento rápido e umidade'),
    painel('f5', 'PARANÁ · NESTA NOITE', 'Chuva forte pode atingir', 'o norte e o sudoeste', ate=vento_noite),
    contador('f5', 'SUL · AVISO AMARELO · PREVISÃO', 60, 'km/h', 'Vento previsto nesta noite'),
    contador('f6', 'RS · TERÇA · AVISO LARANJA', 389, 'municípios', 'Válido das 09h07 às 23h59'),
    contador('f7', 'SC · TERÇA · AVISO LARANJA', 210, 'municípios', 'Santa Catarina', ate=troca_pr_aviso),
    contador('f7', 'PR · TERÇA · AVISO LARANJA', 141, 'municípios', 'Paraná'),
    painel('f8', 'SUL · QUARTA · PREVISÃO', 'Ainda há risco de chuva forte', ate=em('f8', '50') - 1),
    contador('f8', 'SUL · QUARTA · AVISO AMARELO', 50, 'mm/dia', 'Limite nas áreas em aviso', ate=ini('f9')),
    painel('f9', 'COMENTA AQUI', 'DE ONDE VOCÊ É?', 'COMO ESTÁ AÍ?'),
]
paineis = sorted((p for p in paineis if p['fim'] > p['ini']), key=lambda p: p['ini'])
for p, seguinte in zip(paineis, paineis[1:]):
    p['fim'] = min(p['fim'], seguinte['ini'])

def fonte(desde, ate, html):
    if ate > desde:
        fontes.append({'ini': desde, 'fim': ate, 'html': html})


fonte(CAPA, ini('f2'), '<b>INMET</b> · previsão para terça · imagens de segunda')
fonte(ini('f2'), ini('f5'), f'<b>Meteorologia · {DATA}</b> · registro desta segunda')
fonte(ini('f5'), vento_noite, f'<b>Meteorologia · {DATA}</b> · previsão para esta noite')
fonte(vento_noite, MAP0 if MAP1 > MAP0 else ini('f8'), '<b>INMET</b> · previsão · imagens de segunda')
if MAP1 > MAP0:
    fonte(MAP0, MAP1, '<b>INMET · terça-feira</b> · amarelo e laranja marcam as áreas em aviso')
    fonte(MAP1, ini('f8'), '<b>INMET</b> · previsão · imagens de segunda')
fonte(ini('f8'), ini('f9'), '<b>INMET</b> · previsão para quarta · imagens de segunda')
cta = {'ini': ini('f10'), 'fim': DUR, 'a': 'APRENDA IA', 'b': 'inema.club', 'img': False}
assert em('f10', 'inema.club') < DUR

# ---------------------------------------------------------------- legenda (blocos de até 3 palavras)
AM = "#FACC15"
CORES = {"chuva": "#5ec8ff", "gelo": "#5ec8ff", "nino": "#5ec8ff",
         "calor": "#ff8c1a", "dispararam": "#ff8c1a", "graus": "#ff8c1a", "combustivel": "#ff8c1a", "arrancaram": "#ff2a1f",
         "tempestade": "#ff2a1f", "tempestades": "#ff2a1f", "granizo": "#ff2a1f", "estragos": "#ff2a1f", "telhados": "#ff2a1f",
         "vento": "#ff8c1a", "aviso": "#ff8c1a", "dispara": "#ff8c1a", "atencao": "#ff8c1a", "atento": "#ff8c1a", "comenta": AM,
         "inteligencia": AM, "artificial": AM}
LUGAR = {"sul", "rio", "grande", "oeste", "norte", "santa", "catarina", "parana", "paranavai", "inemaclub", "cidade", "rastro", "gaucho", "serra"}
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
