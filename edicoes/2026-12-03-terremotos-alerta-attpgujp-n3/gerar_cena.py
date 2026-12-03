#!/usr/bin/env python3
"""Gera cena.js para o alerta attpgujp, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
OFICIAL = AQUI / "pesquisa/oficial"
DATA = "03/12/2026"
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


def ini(fid):
    return FALA[fid]["ini"]


def fim(fid):
    return FALA[fid]["fim"]


DUR = round(fim(T[-1]["id"]) + 1.4, 2)
EID = "attpgujp"
evento = json.loads((OFICIAL / f"{EID}.geojson").read_text())
props = evento["properties"]
lon, lat, prof = evento["geometry"]["coordinates"]
brasilia = dt.timezone(dt.timedelta(hours=-3))
hora = dt.datetime.fromtimestamp(props["time"] / 1000, brasilia).strftime("%Hh%M")
mag = f"{props['mag']:.1f}".replace(".", ",")
epicentro = {"lon": lon % 360, "lat": lat}
adak = {"lon": -176.65 % 360, "lat": 51.88}


def k(t, lon, lat, zoom):
    return {"t": round(t, 3), "lon": lon, "lat": lat, "zoom": zoom, "pitch": 0}


capa_fim = min(3.6, fim("f1"))
camera = [
    k(0, 181.08, 51.95, 5.7),
    k(capa_fim, 181.08, 51.95, 5.7),
    k(ini("f2"), 180.87, 51.74, 6.0),
    k(ini("f3"), 180.87, 51.74, 5.65),
    k(ini("f4"), 180.68, 51.04, 4.75),
    k(ini("f5"), 180.0, 50.0, 4.1),
    k(DUR, 184.0, 48.0, 3.8),
]
sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [144, 158, 184]}
vetor = [{"ini": -2, "fim": ini("f5") + .85}]
placas = [{"ini": -2, "fim": DUR + 2}]
ondas = [
    {"id": EID, **epicentro, "ini": -.8, "fim": capa_fim + .35,
     "cor": [255, 119, 86], "raio": 255, "periodo": 2.4},
]


def contornos():
    dados = json.loads((OFICIAL / f"{EID}_mmi.json").read_text())
    linhas = []
    for f in dados["features"]:
        cor_hex = f["properties"]["color"]
        cor = [int(cor_hex[i:i + 2], 16) for i in (1, 3, 5)]
        segmentos = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "LineString":
            segmentos = [segmentos]
        for segmento in segmentos:
            linhas.append({
                "mmi": f["properties"]["value"], "cor": cor,
                "p": [[round(lon % 360, 4), round(lat, 4)] for lon, lat in segmento],
            })
    return linhas


shake = [{"id": EID, "ini": capa_fim, "fim": ini("f2") + .15,
          "linhas": contornos(), "passo": .16}]
corte = {
    "ini": ini("f2"), "fim": ini("f3"), "titulo": "CORTE ESQUEMÁTICO",
    "max_km": 40, "crosta_km": 26, "passo_km": 10, "predios": [],
    "marcas": [{"nome": "ILHAS ALEUTAS", "mag": mag, "prof": prof, "x": 520,
                "t": ini("f2"), "cor": "#ff554a"}],
}
pinos = [
    {"nome": "EPICENTRO", "sub": f"275 km a oeste-sudoeste de Adak · {hora} BRT",
     **epicentro, "ini": -.5, "fim": ini("f2") - .1, "h": 56},
    {"nome": "ADAK · ALASCA", **adak, "ini": capa_fim, "fim": ini("f2") - .1, "h": 55},
    {"nome": "ILHAS ALEUTAS", "sub": f"Terremoto de magnitude {mag}",
     **epicentro, "ini": ini("f3") + .3, "fim": ini("f5") + .3, "h": 58},
]

hero = [{
    "ini": -1, "fim": capa_fim,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:86px;margin-top:16px">MAGNITUDE {mag}</div>'
            '<div class="t4" style="font-size:38px">Ilhas Aleutas, Alasca · USGS</div>',
}]


def itens(a, b, titulo, texto, rodape=""):
    return {"ini": a, "fim": b, "k": titulo, "l": rodape,
            "itens": [{"t": a, "txt": texto}]}


paineis = [
    itens(capa_fim, ini("f2"), "SHAKEMAP · USGS / AK",
          "Intensidade estimada", "As cores indicam o grau de tremor em cada área."),
    itens(ini("f3") + .15, ini("f4"), "BOLETIM INFORMATIVO · NOAA / NTWC",
          "Tsunami não esperado", "Emitido às 08h03 BRT · 03/12/2026"),
    itens(ini("f4"), ini("f5"), "DE ONDE VOCÊ ASSISTE?",
          "De que região e de que cidade você é?"),
]
cta = {"ini": ini("f5"), "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": -.5, "fim": capa_fim, "html": "USGS · Magnitude preliminar · Ondas ilustrativas"},
    {"ini": capa_fim, "fim": ini("f2"), "html": "ShakeMap automático · Alaska Earthquake Center via USGS"},
    {"ini": ini("f2"), "fim": ini("f3"), "html": "USGS · Profundidade preliminar de 14 km · Corte esquemático"},
    {"ini": ini("f3"), "fim": ini("f4"), "html": "NOAA / National Tsunami Warning Center · Boletim nº 1"},
    {"ini": ini("f5"), "fim": DUR + 1, "html": "INEMA · inema.club"},
]

# ---------- legenda karaokê ----------
AM = "#FACC15"
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"alasca", "adak", "tsunami", "inema", "inemaclub", "regiao", "cidade"}
NUM = re.compile(r"\d")
legenda = []
for t in T:
    bloco = []
    for i, p in enumerate(t["palavras"]):
        w = p["w"]; k = n(w)
        cor = CORES.get(k) or (AM if k in LUGAR else None) or (AM if NUM.search(k) else None)
        bloco.append({"w": w, "t": p["t"], **({"cor": cor} if cor else {})})
        nxt = len(t["palavras"][i + 1]["w"]) if i + 1 < len(t["palavras"]) else 0
        if len(bloco) == 3 or w[-1:] in ".?!,:" or i == len(t["palavras"]) - 1 or sum(len(b["w"]) + 1 for b in bloco) + nxt > 18:
            legenda.append({"ini": bloco[0]["t"] - .05, "fim": p["f"] + .12, "palavras": bloco})
            bloco = []
for a, b in zip(legenda, legenda[1:]):
    a["fim"] = min(a["fim"] + .16, b["ini"])

C = {
    "layout": "canto" if CANTO else "avatar" if AVATAR else "cheio",
    "padding_baixo": 640 if CANTO else 820, "padding_topo": 0 if AVATAR else 200,
    "duracao": DUR, "marca": "INEMA · TERREMOTOS", "selo": f"USGS · {DATA}",
    "camera": camera, "sat": sat, "vetor": vetor, "repetir": True,
    "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta,
    "fontes": fontes, "legenda": legenda, "ondas": ondas,
    "shake": shake, "placas": placas, "corte": corte,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s · {len(legenda)} blocos de legenda · {len(shake)} ShakeMaps")
