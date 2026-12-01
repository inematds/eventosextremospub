#!/usr/bin/env python3
"""Terremoto grande 01/12/2026 (piloto do modelo de terremotos). Motor: motor-sismo/ (mapa do mundo, 9:16, layout canto).
Dados reais do USGS em pesquisa/bruto/. --canto usa avatar/tempos.json."""
import datetime as dt, difflib, json, math, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
DATA = "01/12/2026"
CANTO = "--canto" in sys.argv
AVATAR = "--avatar" in sys.argv or CANTO
T = json.loads((AQUI / ("avatar/tempos.json" if AVATAR else "tempos.json")).read_text())


def n(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())


def roteiro(t, texto):
    """troca as palavras ouvidas pelo Whisper pelas do roteiro (campo legenda), mantendo os tempos."""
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
        if n(palavra) in n(p["w"]):
            achou += 1
            if achou == k:
                return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in FALA[fid]["palavras"]))


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.4, 2)

# ---------- dados reais (USGS) ----------
def feats(nome):
    return json.loads((BR / nome).read_text())["features"]


def hora(ms):
    return (dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc) - dt.timedelta(hours=3)).strftime("%d/%m %H:%M")


DIA = sorted(feats("usgs_all_day.geojson"), key=lambda f: f["properties"]["time"])
SEM = sorted(feats("usgs_4.5_week.geojson"), key=lambda f: f["properties"]["time"])
assert len(DIA) == 289 and sum(1 for f in DIA if f["properties"]["mag"] >= 4.5) == 22, "feed mudou: confira falas"
assert len(SEM) == 103 and sum(1 for f in SEM if f["properties"]["mag"] >= 6) == 5, "feed mudou: confira falas"


def lista(fs, t0=None, t1=None):
    t0 = t0 or fs[0]["properties"]["time"]; t1 = t1 or fs[-1]["properties"]["time"]
    return [{"p": [round(L360(f["geometry"]["coordinates"][0]), 3), round(f["geometry"]["coordinates"][1], 3)],
             "m": round(f["properties"]["mag"] or 0, 1), "prof": round(f["geometry"]["coordinates"][2], 1),
             "tr": round((f["properties"]["time"] - t0) / max(1, t1 - t0), 4), "h": hora(f["properties"]["time"])} for f in fs]


L360 = lambda x: x + 360 if x < 0 else x   # mundo centrado no Pacífico (C.repetir)
AL = {"lon": 177.149, "lat": 51.769}       # us6000uee5 M7,4
MX = {"lon": L360(-93.598), "lat": 16.475}       # us6000uei4 M6,8
KA = {"lon": 157.993, "lat": 53.705}       # us6000ue3p M6,7
LA = {"lon": L360(-118.460), "lat": 33.857}      # ci41581136 M5,0
perto = lambda f: math.hypot((f["geometry"]["coordinates"][0] - AL["lon"]) * math.cos(math.radians(AL["lat"])),
                             f["geometry"]["coordinates"][1] - AL["lat"]) * 111 < 250
REPL = [f for f in DIA if perto(f)]
assert len(REPL) == 80

# contornos de intensidade do ShakeMap (México)
cm = json.loads((BR / "us6000uei4_cont_mmi.json").read_text())
linhas = []
for f in cm["features"]:
    cor = [int(f["properties"]["color"][i:i + 2], 16) for i in (1, 3, 5)]
    for l in f["geometry"]["coordinates"]:
        linhas.append({"mmi": f["properties"]["value"], "cor": cor, "p": [[round(L360(x), 3), round(y, 3)] for x, y in l]})

# ---------- câmera ----------
def K(t, r, pitch=0, bearing=0):
    return {"t": round(t, 3), "lon": r["lon"], "lat": r["lat"], "zoom": r["zoom"], "pitch": pitch, "bearing": bearing}


MUNDO = {"lon": 200, "lat": 4, "zoom": 1.55}     # Pacífico no centro: Alasca, México, Kamchatka e Tonga juntos
Z = 3.0
camera = [K(0, MUNDO), K(ini("f2") + .3, MUNDO), K(fim("f2") - .2, {**MUNDO, "lon": 196, "zoom": 1.62})]
camera += [K(ini("f3") + 1.4, {**AL, "zoom": Z}, 30), K(fim("f3"), {**AL, "zoom": Z}, 30),
           K(ini("f4") + 1.6, {**AL, "zoom": 6.0}, 40, -10), K(fim("f4") - .2, {**AL, "zoom": 6.4}, 40, 8)]
camera += [K(ini("f5") + 1.4, {**MX, "zoom": Z}, 30), K(fim("f5"), {**MX, "zoom": 3.1}, 30, 6)]
camera += [K(ini("f8") + 1.3, {**MX, "zoom": 5.5}, 40, -8), K(fim("f8"), {**MX, "zoom": 5.7}, 40, 8)]
camera += [K(ini("f9") + 1.0, {**KA, "zoom": 2.8}, 25), K(em("f9", "Los") - .2, {**KA, "zoom": 2.9}, 25),
           K(em("f9", "Los") + 1.2, {**LA, "zoom": Z}, 25), K(fim("f9"), {**LA, "zoom": 3.1}, 25)]
camera += [K(ini("f10") + 1.2, MUNDO), K(DUR, {**MUNDO, "lon": 206, "zoom": 1.6})]
camera.sort(key=lambda x: x["t"])
# satélite borra acima de 3,2: zoom maior só com o mapa vetorial (C.vetor)
VETOR = [{"ini": ini("f4"), "fim": fim("f4") + .2}, {"ini": ini("f8") - .1, "fim": fim("f8") + .2}]
assert all(x["zoom"] <= 3.2 or any(w["ini"] + .8 <= x["t"] <= w["fim"] for w in VETOR) for x in camera), "zoom > 3,2 fora do vetor"

SAT = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [135, 145, 165]}

# ---------- fotos (Codex, selo ilustração) ----------
telas = []


def tela(src, a, b, fade=.25):
    assert 0 <= a < b, (src, a, b)
    caminho = f"imgs/{src}.jpg"
    if not (AQUI / caminho).is_file():
        raise FileNotFoundError(caminho)
    telas.append({"src": caminho, "ini": round(a, 3), "fim": round(b, 3), "fade": fade, "zoom": .05, "selo": "ILUSTRAÇÃO"})


dez = em("f1", "Dez")
tela("capa", 0, dez - .05, fade=.12)
tela("sismografo", dez - .1, fim("f1") + .1)
tela("alasca", em("f3", "Aleutas") + .3, em("f3", "alerta") - .05)
tela("sirene", em("f3", "alerta") - .1, fim("f3") + .1)
tela("chiapas", ini("f7") + .2, em("f7", "catedral") + 1.6)
tela("estrada", em("f7", "rodovia") - .3, fim("f7") + .1)
tela("kamchatka", em("f9", "Kamchatka") + .2, em("f9", "Los") - .3)
tela("losangeles", em("f9", "29") - 1.2, fim("f9") + .05)

# ---------- camadas sísmicas ----------
sismos = [
    {"id": "dia", "ini": ini("f2") + .2, "fim": fim("f2") + .5, "dur": max(2.5, em("f2", "289") - ini("f2") - .2), "base": 5.5,
     "dados": lista(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "repl", "ini": em("f4", "terra") - .2, "fim": fim("f4") + .3, "dur": max(2.0, em("f4", "80") - em("f4", "terra")), "base": 7,
     "dados": lista(REPL), "relogio": "RÉPLICAS · ALEUTAS"},
    {"id": "sem", "ini": ini("f10") + .2, "fim": fim("f11"), "dur": max(2.5, em("f10", "103") - ini("f10") - .2), "base": 5.5,
     "dados": lista(SEM), "relogio": "USGS · 7 DIAS · M4,5+"},
]
ondas = [
    {"id": "al", **AL, "ini": ini("f3") + .8, "fim": em("f4", "terra"), "cor": [255, 59, 48], "raio": 220},
    {"id": "mx", **MX, "ini": ini("f5") + .8, "fim": fim("f5") + .2, "cor": [255, 149, 0], "raio": 200},
    {"id": "mx2", **MX, "ini": ini("f8"), "fim": fim("f8"), "cor": [255, 149, 0], "raio": 160},
    {"id": "ka", **KA, "ini": ini("f9") + .6, "fim": em("f9", "Kamchatka") + .3, "cor": [255, 149, 0], "raio": 180},
    {"id": "la", **LA, "ini": em("f9", "Los") + .4, "fim": em("f9", "29") - 1.1, "cor": [255, 59, 48], "raio": 160},
]
shake = [{"id": "mx8", "ini": ini("f8") + .2, "fim": fim("f8"), "linhas": linhas, "passo": .35}]
placas = {"ini": em("f2", "placas") - .6, "fim": fim("f2") + .4}
placas2 = {"ini": ini("f10"), "fim": DUR}
corte = {"ini": ini("f6"), "fim": fim("f6"), "titulo": "PROFUNDIDADE REAL", "max_km": 160, "crosta_km": 35, "passo_km": 40,
         "marcas": [{"nome": "ALASCA", "mag": "7,4", "prof": 10, "x": 330, "t": em("f6", "Alasca") - .3, "cor": "#ff3b30", "forca": 1.3},
                    {"nome": "MÉXICO", "mag": "6,8", "prof": 138.6, "x": 760, "t": em("f6", "México") - .3, "cor": "#ff9500", "forca": .8}]}
sismograma = {"ini": 0, "fim": dez - .05, "top": 1000, "picos": [{"t": .25, "amp": 58, "dur": 1.2},
                                                                   {"t": em("f1", "7,4") - .2, "amp": 62, "dur": 1.4},
                                                                   {"t": em("f1", "6,8") - .2, "amp": 48, "dur": 1.1}]}
tremor = [{"ini": 0, "dur": 1.4, "amp": 16}, {"ini": em("f1", "7,4") - .2, "dur": 1.2, "amp": 12},
          {"ini": ini("f3") + .9, "dur": 1.4, "amp": 10}, {"ini": em("f5", "tremeu") - .1, "dur": 1.3, "amp": 12},
          {"ini": em("f6", "sacudiu") - .1, "dur": 1.2, "amp": 9}]

# ---------- pinos ----------
pinos = [
    {"nome": "ILHAS ALEUTAS · ALASCA", "sub": "M 7,4 · 10 km · 30/11 00:07", **AL, "ini": ini("f3") + 1.0, "fim": em("f3", "Aleutas") + .3, "h": 110},
    {"nome": "ILHAS ALEUTAS", "sub": "réplicas desde 30/11", **AL, "ini": ini("f4") + .2, "fim": fim("f4"), "h": 90},
    {"nome": "CHIAPAS · MÉXICO", "sub": "M 6,8 · 138 km · 30/11 10:36", **MX, "ini": ini("f5") + 1.0, "fim": fim("f5"), "h": 110},
    {"nome": "CHIAPAS", "sub": "intensidade estimada · ShakeMap", **MX, "ini": ini("f8") + .3, "fim": fim("f8"), "h": 90},
    {"nome": "KAMCHATKA · RÚSSIA", "sub": "M 6,7 · 191 km · 28/11", **KA, "ini": ini("f9") + .8, "fim": em("f9", "Kamchatka") + .3, "h": 100},
    {"nome": "LOS ANGELES · EUA", "sub": "M 5,0 · 13 km · 28/11", **LA, "ini": em("f9", "Los") + .5, "fim": em("f9", "29") - 1.1, "h": 100},
]

# ---------- hero (capa, quadro 0 sem fade) ----------
hero = [{
    "ini": 0, "fim": dez - .05,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:118px">TERREMOTO<br>GRANDE</div>'
            '<div class="t2" style="font-size:112px">MAGNITUDE 7,4</div>'
            '<div class="t4">Alasca · alerta de tsunami<br>e 6,8 no México · USGS<br><span style="display:inline-block;background:#151b22;color:#fff;border-radius:7px;padding:3px 9px;margin-top:7px;font:800 25px Inter;letter-spacing:1px">ILUSTRAÇÃO</span></div>'
}]

# ---------- painéis ----------
VERM, LAR, AZUL = "#ff3b30", "#ff9500", "#5ec8ff"


def painel(fid, palavra, numero, dec, cor, unidade, titulo, linha, a=None, b=None, k=1):
    inicio = em(fid, palavra, k) - 1
    return {"ini": round(a if a is not None else max(ini(fid), min(ini(fid) + 1.4, inicio)), 3), "fim": round(b if b is not None else fim(fid), 3),
            "k": titulo, "contador": {"de": 0, "ate": numero, "dec": dec, "ini": round(inicio, 3), "dur": 1, "cor": cor, "unid": unidade}, "l": linha}


it = lambda fid, pal, txt: {"t": em(fid, pal), "txt": txt}
corte22 = em("f2", "22")
paineis = [
    painel("f2", "289", 289, 0, "#fff", "TREMORES", "MUNDO · ÚLTIMAS 24 HORAS", "USGS · até 01/12 às 02h56", b=corte22 - 1.1),
    painel("f2", "22", 22, 0, VERM, "ACIMA DE 4,5", "MAGNITUDE 4,5 OU MAIS", "Em laranja: limites das placas tectônicas", a=corte22 - 1.05),
    painel("f3", "7,4", 7.4, 1, VERM, "MAGNITUDE", "ILHAS ALEUTAS · ALASCA", "10 km de profundidade · alerta de tsunami cancelado"),
    painel("f4", "6", 6.0, 1, LAR, "RÉPLICA", "5 MINUTOS DEPOIS", "USGS · 30/11 às 00h12", b=em("f4", "terra") - .2),
    painel("f4", "80", 80, 0, VERM, "TREMORES", "NA REGIÃO · ÚLTIMAS 24 H", "12 deles acima de 4,5 · USGS", a=em("f4", "terra") - .15),
    painel("f5", "6,8", 6.8, 1, LAR, "MAGNITUDE", "CHIAPAS · MÉXICO", "138 km de profundidade · 10h36 de Brasília"),
    painel("f7", "40", 40, 0, VERM, "IMÓVEIS", "CHIAPAS · MAIS DE", "Escolas, hospitais, casas e igrejas · Protección Civil"),
    painel("f8", "2,4", 2.4, 1, LAR, "MILHÕES", "PESSOAS NA ÁREA DO TREMOR", "Leve a moderado · estimativa USGS PAGER"),
    painel("f9", "6,7", 6.7, 1, LAR, "MAGNITUDE", "KAMCHATKA · SÁBADO", "191 km de profundidade · USGS", b=em("f9", "Los") - .3),
    painel("f9", "29", 29027, 0, VERM, "SENTIRAM", "LOS ANGELES · M 5,0", "Relatos ao USGS · \"Você sentiu?\"", a=em("f9", "Los") - .25),
    {"ini": round(ini("f10") + 1.0, 3), "fim": round(fim("f10"), 3), "k": "7 DIAS · 103 ACIMA DE 4,5 · MAIORES",
     "ranking": {"itens": [{"nome": "Aleutas, Alasca", "v": 7.4}, {"nome": "Chiapas, México", "v": 6.8},
                           {"nome": "Kamchatka, Rússia", "v": 6.7}, {"nome": "Maurício–Reunião", "v": 6.4},
                           {"nome": "Aleutas (réplica)", "v": 6.0}],
                 "cor": LAR, "cor_top": VERM, "dec": 1, "ini": em("f10", "103") - 1, "dur": 1.2}},
    {"ini": ini("f11"), "fim": fim("f11"), "k": "COMENTA AQUI",
     "itens": [it("f11", "região", "De que região você é?"), it("f11", "cidade", "E de que cidade?")]},
]
cta = {"ini": ini("f12"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {"ini": em("f12", "inema"), "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": 0, "fim": fim("f1"), "html": "USGS · M7,4 us6000uee5 · M6,8 us6000uei4 · horário de Brasília"},
    {"ini": ini("f2"), "fim": fim("f2"), "html": "USGS · feed das últimas 24 h · placas: PB2002 (Bird, 2003)"},
    {"ini": ini("f3"), "fim": fim("f3"), "html": "USGS us6000uee5 · tsunami: NTWC via CNN e ABC · 30/11"},
    {"ini": ini("f4"), "fim": fim("f4"), "html": "USGS · tremores a menos de 250 km do epicentro, últimas 24 h"},
    {"ini": ini("f5"), "fim": fim("f5"), "html": "USGS us6000uei4 · intensidade: USGS ShakeMap"},
    {"ini": ini("f6"), "fim": fim("f6"), "html": "USGS · profundidade dos hipocentros · esquema"},
    {"ini": ini("f7"), "fim": fim("f7"), "html": "Protección Civil de Chiapas (Diario Cambio 22) · Nación321 · 30/11"},
    {"ini": ini("f8"), "fim": fim("f8"), "html": "USGS PAGER · população em intensidade IV–V (estimativa)"},
    {"ini": ini("f9"), "fim": fim("f9"), "html": "USGS us6000ue3p e ci41581136 · relatos \"Did You Feel It?\""},
    {"ini": ini("f10"), "fim": fim("f10"), "html": "USGS · feed de 7 dias, magnitude 4,5 ou mais"},
    {"ini": ini("f11"), "fim": DUR, "html": "INEMA · inema.club · mapa: NASA Blue Marble"},
]

# ---------- legenda karaokê ----------
AM = "#FACC15"
CORES = {"terremoto": VERM, "tsunami": AZUL, "replica": LAR, "tremores": VERM, "danificados": VERM, "profundidade": AZUL, "fundo": AZUL}
LUGAR = {"alasca", "aleutas", "mexico", "chiapas", "kamchatka", "russia", "los", "angeles", "tuxtla", "gutierrez", "ilhas",
         "inema", "inemaclub", "regiao", "cidade", "brasilia"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        nxt = len(t["palavras"][i + 1]["w"]) if i + 1 < len(t["palavras"]) else 0
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1 or sum(len(b["w"]) + 1 for b in bloco) + nxt > 18:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(max(a["fim"], b["ini"]), b["ini"])

C = {"layout": "canto" if CANTO else "avatar" if AVATAR else "cheio", "padding_baixo": 640 if CANTO else 820,
     "duracao": DUR, "padding_topo": 0 if AVATAR else 200, "marca": "INEMA · TERREMOTOS", "selo": "USGS · 01/12/2026",
     "camera": camera, "sat": SAT, "telas": telas, "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta, "club": club,
     "fontes": fontes, "legenda": legenda, "sismos": sismos, "ondas": ondas, "shake": shake, "placas": placas,
     "corte": corte, "sismograma": sismograma, "tremor": tremor, "repetir": True, "vetor": VETOR}
C["placas"] = [placas, placas2]   # o motor-sismo aceita lista de janelas
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s, {len(legenda)} blocos, zoom máximo {max(x['zoom'] for x in camera)} (só no vetor), {len(telas)} imagens")
