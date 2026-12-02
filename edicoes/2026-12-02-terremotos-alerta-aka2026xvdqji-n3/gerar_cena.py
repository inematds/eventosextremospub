#!/usr/bin/env python3
"""Alerta de Point MacKenzie, 02/12/2026. Motor-sismo, GEO=geo-mundo.js.
--canto usa avatar/tempos.json."""
import difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
OFICIAL = AQUI / "pesquisa/oficial"
DATA = "02/12/2026"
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


def em(fid, palavra):
    return next(p["t"] for p in FALA[fid]["palavras"] if n(p["w"]) == n(palavra))


def ini(fid):
    return FALA[fid]["ini"]


def fim(fid):
    return FALA[fid]["fim"]


DUR = round(fim("f5") + 1.4, 2)
VERM, AZUL, AM = "#ff3b30", "#5ec8ff", "#FACC15"

# O catálogo preferido dá a origem. O ShakeMap v2 fornece só intensidade.
evento = json.loads((OFICIAL / "usgs-evento.geojson").read_text())
lon, lat, prof = evento["geometry"]["coordinates"]
mag = evento["properties"]["mag"]
mag_txt = f"{mag:.1f}".replace(".", ",")
prof_txt = f"{prof:.1f}".replace(".", ",")
epicentro = {"lon": lon, "lat": lat}

contornos = json.loads((OFICIAL / "usgs-cont-mmi.json").read_text())
linhas = []
for f in contornos["features"]:
    props = f["properties"]
    cor = [int(props["color"][i:i + 2], 16) for i in (1, 3, 5)]
    for linha in f["geometry"]["coordinates"]:
        linhas.append({"mmi": props["value"], "cor": cor, "p": linha})

fim_capa = max(4.0, em("f1", "Alasca"))
ini_mapa = em("f2", "mapa") - .25
ini_noaa = ini("f3")
ini_pergunta = ini("f4")
ini_fecho = ini("f5")


def K(t, lon, lat, zoom):
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom}


# Enquadramento regional primeiro, aproximação gradual até a vista do ShakeMap.
camera = [K(0, lon - 1.5, lat - .7, 4.65),
          K(fim_capa - .5, lon - 1.5, lat - .7, 4.65),
          K(ini_mapa + .4, lon + .2, lat - .15, 6.1)]

ondas = [{"id": "point-mackenzie", **epicentro, "ini": -.4, "fim": ini("f2") + .2,
          "cor": [255, 59, 48], "raio": 154, "periodo": 1.9}]
placas = [{"ini": -.6, "fim": ini("f2") + .1},
          {"ini": ini_noaa, "fim": DUR}]
corte = {"ini": ini("f2") - .12, "fim": ini_mapa + .2,
         "titulo": f"HIPOCENTRO · {prof_txt} KM",
         "max_km": 60, "passo_km": 15, "crosta_km": 35, "predios": [],
         "marcas": [{"nome": "ALASCA", "mag": mag_txt, "prof": prof, "x": 480,
                     "t": ini("f2") + .05, "cor": VERM}]}
shake = [{"id": "alasca-mmi", "ini": ini_mapa, "fim": ini_noaa + .15,
          "linhas": linhas, "passo": .13}]

pinos = [{"nome": "POINT MACKENZIE · ALASCA", "sub": "Epicentro a 9 km a noroeste",
          **epicentro, "ini": fim_capa - .25, "fim": ini("f2") + .12, "h": 86},
         {"nome": "EPICENTRO", "sub": f"Magnitude {mag_txt} · USGS", **epicentro,
          "ini": ini_noaa + .2, "fim": ini_fecho, "h": 72}]

hero = [{
    "ini": 0, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div><div class="t1" style="font-size:116px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:106px">MAGNITUDE {mag_txt}</div>'
            '<div class="t4">Point MacKenzie, Alasca · USGS</div>'
}]

paineis = [
    {"ini": ini_mapa, "fim": ini_noaa, "k": "SHAKEMAP · ALASCA",
     "itens": [{"t": ini_mapa, "txt": "INTENSIDADE ESTIMADA"}],
     "l": "Contornos de intensidade do tremor do solo · USGS"},
    {"ini": ini_noaa, "fim": ini_pergunta, "k": "NOAA · BOLETIM INFORMATIVO Nº 1",
     "itens": [{"t": ini_noaa, "txt": "SEM PERIGO DE TSUNAMI"}],
     "l": "Emitido às 02h11 de Brasília · 20h11 de 01/12 no Alasca"},
    {"ini": ini_pergunta, "fim": ini_fecho, "k": "DE ONDE VOCÊ ACOMPANHA?",
     "itens": [{"t": ini_pergunta, "txt": "De que região e de que cidade você é?"}]},
]
cta = {"ini": ini_fecho, "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
fontes = [
    {"ini": 0, "fim": ini("f2"), "html": "USGS · 02h09 de Brasília · 20h09 de 01/12 no Alasca"},
    {"ini": ini("f2"), "fim": ini_mapa, "html": "USGS · corte esquemático com profundidade em escala"},
    {"ini": ini_mapa, "fim": ini_noaa, "html": "USGS/AEC · ShakeMap v2 · intensidade estimada por local"},
    {"ini": ini_noaa, "fim": ini_pergunta, "html": "NOAA/NTWC · tsunami.gov · boletim de 02/12 às 05h11 UTC"},
    {"ini": ini_pergunta, "fim": DUR, "html": "USGS · cartografia: Natural Earth · placas tectônicas: PB2002"},
]

# Legenda karaokê com a grafia do roteiro e os tempos da narração.
CORES = {"terremoto": VERM, "tsunami": AZUL, "profundidade": AZUL}
LUGAR = {"alasca", "point", "mackenzie", "inemaclub", "regiao", "cidade"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]
        k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or ("#ff2a1f" if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        nxt = len(t["palavras"][i + 1]["w"]) if i + 1 < len(t["palavras"]) else 0
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1 or sum(len(b["w"]) + 1 for b in bloco) + nxt > 18:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = b["ini"]

C = {
    "layout": "canto" if CANTO else "avatar" if AVATAR else "cheio",
    "padding_baixo": 640 if CANTO else 820,
    "padding_topo": 0 if AVATAR else 200,
    "duracao": DUR, "marca": "INEMA · TERREMOTOS", "selo": f"USGS · {DATA}",
    "camera": camera, "vetor": [{"ini": -.8, "fim": DUR + .8}],
    "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta,
    "fontes": fontes, "legenda": legenda, "ondas": ondas, "shake": shake,
    "placas": placas, "corte": corte,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s, {len(legenda)} blocos de legenda, {len(linhas)} contornos oficiais")
