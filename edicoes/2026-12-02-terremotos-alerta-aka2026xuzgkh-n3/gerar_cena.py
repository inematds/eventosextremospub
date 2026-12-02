#!/usr/bin/env python3
"""Alerta de Nanwalek em 02/12/2026. Motor-sismo, GEO=geo-mundo.js.
Use --canto para gerar a cena com os tempos do avatar.
"""
import difflib
import json
import re
import sys
import unicodedata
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

# Origem preferida para o epicentro e a profundidade. ShakeMap v2 para intensidade.
evento = json.loads((OFICIAL / "usgs.geojson").read_text())
assert evento["id"] == "aka2026xuzgkh"
lon, lat, profundidade = evento["geometry"]["coordinates"]
epicentro = {"lon": lon, "lat": lat}
magnitude = evento["properties"]["mag"]
mag = f"{magnitude:.1f}".replace(".", ",")

linhas = []
contornos = json.loads((OFICIAL / "cont_mmi.json").read_text())
for feicao in contornos["features"]:
    props = feicao["properties"]
    cor = list(bytes.fromhex(props["color"][1:]))
    for linha in feicao["geometry"]["coordinates"]:
        linhas.append({"mmi": props["value"], "cor": cor, "p": linha})

# A composição de conferência e a versão --canto usam os mesmos eventos visuais.
fim_capa = max(3.3, ini("f2") - 1.7)
inicio_corte = ini("f2")
inicio_shake = min(fim("f2") - 1.0, max(inicio_corte + 3.2, em("f2", "profundidade") + .55))
inicio_boletim = ini("f3")
inicio_pergunta = ini("f4")
inicio_cta = ini("f5")

def quadro(t, lon, lat, zoom):
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 0, "bearing": 0}


camera = [
    quadro(0, -151.7, 59.4, 4.9),
    quadro(fim_capa, -151.7, 59.4, 4.9),
    quadro(inicio_corte, -151.9, 59.3, 6.8),
    quadro(inicio_shake, -152.0, 59.4, 6.7),
    quadro(inicio_boletim, -152.1, 59.5, 6.3),
    quadro(inicio_pergunta, -152.2, 59.6, 5.4),
    quadro(inicio_cta, -151.7, 59.4, 4.9),
    quadro(DUR, -151.7, 59.4, 4.8),
]

hero = [
    {"ini": 0, "fim": fim_capa,
     "html": f'<div class="dt">{DATA}</div>'
             '<div class="t1" style="font-size:114px">TERREMOTO<br>GRANDE</div>'
             f'<div class="t2" style="font-size:103px">MAGNITUDE {mag}</div>'
             '<div class="t4">Perto de Nanwalek, no Alasca · USGS</div>'},
    {"ini": inicio_shake, "fim": inicio_boletim,
     "html": '<div class="t1" style="font-size:70px">INTENSIDADE DO TREMOR</div>'
             '<div class="t4">Contornos de intensidade estimada<br>USGS ShakeMap</div>'},
    {"ini": inicio_boletim, "fim": inicio_pergunta,
     "html": '<div class="t1" style="font-size:77px">SEM PERIGO<br>DE TSUNAMI</div>'
             '<div class="t4">Boletim informativo do NOAA / NTWC<br>'
             '02/12/2026 · 00h01 de Brasília</div>'},
]

# No canto, a área do mapa começa mais acima. O pino entra após a manchete.
inicio_pino = fim_capa if CANTO else 0
pinos = [
    {"nome": "EPICENTRO · ALASCA", "sub": "29 km a oeste-sudoeste de Nanwalek",
     **epicentro, "ini": inicio_pino, "fim": inicio_corte, "h": 108},
] if inicio_pino < inicio_corte else []
ondas = [
    {"id": "nanwalek", **epicentro, "ini": 0, "fim": inicio_corte, "cor": [255, 76, 54],
     "raio": 205, "periodo": 1.9},
]
shake = [
    {"id": "nanwalek", "ini": inicio_shake, "fim": inicio_pergunta, "linhas": linhas, "passo": .16},
]
corte = {
    "ini": inicio_corte, "fim": inicio_shake, "titulo": "HIPOCENTRO A 63,5 KM",
    "max_km": 80, "passo_km": 20, "crosta_km": 35, "predios": [],
    "marcas": [{"nome": "ALASCA", "mag": mag, "prof": profundidade, "x": 510,
                "t": inicio_corte + .15, "cor": "#ff5947", "forca": .4}],
}
paineis = [
    {"ini": inicio_pergunta, "fim": fim("f4"), "k": "DE ONDE VOCÊ ACOMPANHA?",
     "itens": [{"t": em("f4", "região"), "txt": "De que região"},
               {"t": em("f4", "cidade"), "txt": "e de que cidade você é?"}]},
]
fontes = [
    {"ini": 0, "fim": inicio_corte, "html": "<b>USGS / Alaska Earthquake Center</b> · 01/12 às 23h57 de Brasília · ondas ilustrativas"},
    {"ini": inicio_corte, "fim": inicio_shake,
     # O rótulo nativo arredonda para 64 km. A manchete preserva a precisão do USGS.
     "html": "<style>#corte g[clip-path]+line+circle+text{visibility:hidden}</style>"
             "<b>USGS</b> · corte esquemático · profundidade em escala"},
    {"ini": inicio_shake, "fim": inicio_boletim, "html": "<b>USGS ShakeMap</b> · intensidade estimada (MMI)"},
    {"ini": inicio_boletim, "fim": inicio_pergunta, "html": "<b>NOAA / NTWC</b> · boletim informativo nº 1 · tsunami.gov"},
    {"ini": inicio_pergunta, "fim": DUR, "html": "<b>INEMA</b> · inema.club"},
]

cta = {"ini": inicio_cta, "fim": DUR, "a": "APRENDA IA", "b": "inema.club"}
club = {**cta, "ini": em("f5", "inema")}

# Legenda palavra a palavra, igual à do piloto, com os números da edição.
AM = "#FACC15"
CORES = {"terremoto": "#ff3b30", "tsunami": "#5ec8ff", "profundidade": "#5ec8ff"}
LUGAR = {"alasca", "nanwalek", "inema", "inemaclub", "regiao", "cidade"}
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

C = {
    "layout": "canto" if CANTO else "avatar" if AVATAR else "cheio",
    "padding_baixo": 640 if CANTO else 820,
    "duracao": DUR, "padding_topo": 0 if AVATAR else 120,
    "marca": "INEMA · TERREMOTOS", "selo": f"USGS · NOAA · {DATA}",
    "camera": camera, "pinos": pinos, "hero": hero, "paineis": paineis,
    "cta": cta, "club": club, "fontes": fontes, "legenda": legenda,
    "ondas": ondas, "shake": shake, "corte": corte,
    "placas": [{"ini": 0, "fim": inicio_corte}],
    "vetor": [{"ini": 0, "fim": DUR + 1}],
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s, {len(legenda)} blocos de legenda, {len(linhas)} linhas de intensidade")
