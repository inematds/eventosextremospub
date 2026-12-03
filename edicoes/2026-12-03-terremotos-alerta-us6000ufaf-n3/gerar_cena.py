#!/usr/bin/env python3
"""Gera cena.js para o alerta us6000ufaf, no motor-sismo com GEO=geo-mundo.js.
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
DUR = round(fim(T[-1]["id"]) + 1.4, 2)

EVENTO = json.loads((OFICIAL / "us6000ufaf.geojson").read_text())
EID = EVENTO["id"]
lon, lat, profundidade = EVENTO["geometry"]["coordinates"]
propriedades = EVENTO["properties"]
magnitude = f"{propriedades['mag']:.1f}".replace(".", ",")
brasilia = dt.timezone(dt.timedelta(hours=-3))
origem = dt.datetime.fromtimestamp(propriedades["time"] / 1000, brasilia)
horario = origem.strftime("%Hh%M")

epicentro = {"lon": lon % 360, "lat": lat}
adak = {"lon": -176.65 % 360, "lat": 51.88}
centro = {"lon": 180.6, "lat": 52.0 if AVATAR else 51.52}


def quadro(t, zoom):
    return {"t": round(t, 3), **centro, "zoom": zoom, "pitch": 0}


camera = [
    quadro(0, 5.72),
    quadro(ini("f2"), 6.21),
    quadro(ini("f5"), 6.21),
    quadro(DUR, 6.21),
]
vetor = [{"ini": -2, "fim": DUR + 1}]
placas = [{"ini": -2, "fim": DUR + 1}]

fim_capa = max(3.3, min(fim("f1") - 2, 4.0))
inicio_shake = fim_capa - .15
hero = [{
    "ini": -1, "fim": fim_capa,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:86px;margin-top:16px">MAGNITUDE {magnitude}</div>'
            f'<div class="t4" style="font-size:38px">Aleutas, Alasca · {horario} BRT · USGS</div>',
}]


def contornos():
    dados = json.loads((OFICIAL / f"{EID}_mmi.json").read_text())
    linhas = []
    for f in dados["features"]:
        cor_hex = f["properties"]["color"]
        cor = [int(cor_hex[i:i + 2], 16) for i in (1, 3, 5)]
        geometria = f["geometry"]
        segmentos = geometria["coordinates"]
        if geometria["type"] == "LineString":
            segmentos = [segmentos]
        for segmento in segmentos:
            linhas.append({
                "mmi": f["properties"]["value"], "cor": cor,
                "p": [[round(x % 360, 4), round(y, 4)] for x, y in segmento],
            })
    return linhas


ondas = [{
    "id": EID, **epicentro, "ini": -1.5, "fim": fim_capa,
    "cor": [255, 119, 86], "raio": 210, "periodo": 2.2,
}]
shake = [{
    "id": EID, "ini": inicio_shake, "fim": ini("f2") + .25,
    "linhas": contornos(), "passo": .14,
}]
corte = {
    "ini": ini("f2") - .12, "fim": ini("f3") + .12,
    "titulo": "ONDE COMEÇOU O ABALO",
    "max_km": 40, "crosta_km": 7, "passo_km": 10, "predios": [],
    "marcas": [{
        "nome": "SOB O OCEANO", "mag": magnitude, "prof": profundidade,
        "x": 540, "t": max(ini("f2") + .05, em("f2", "18") - 1.35), "cor": "#ff554a",
    }],
}
pinos = [
    {"nome": "EPICENTRO", "sub": f"M {magnitude} · {horario} BRT", **epicentro,
     "ini": fim_capa if AVATAR else -.7, "fim": ini("f2") + .1, "h": 55},
    {"nome": "ADAK", "sub": "Ilhas Aleutas", **adak, "ini": fim_capa if AVATAR else -.7, "fim": ini("f2") + .1, "h": 85},
    {"nome": "EPICENTRO", "sub": "262 km a oeste-sudoeste de Adak", **epicentro,
     "ini": ini("f3"), "fim": fim("f4"), "h": 55},
]
paineis = [
    {"ini": inicio_shake, "fim": ini("f2"), "k": "USGS · SHAKEMAP",
     "itens": [{"t": inicio_shake, "txt": "Intensidade estimada"}],
     "l": "Os contornos mostram como o tremor varia por local."},
    {"ini": ini("f3"), "fim": ini("f4"), "k": "BOLETIM INFORMATIVO · 08H03 BRT",
     "itens": [{"t": ini("f3"), "txt": "Tsunami não esperado"}],
     "l": "Centro Nacional de Alerta de Tsunami dos EUA"},
    {"ini": ini("f4"), "fim": ini("f5"), "k": "DE ONDE VOCÊ ASSISTE?",
     "itens": [{"t": ini("f4"), "txt": "De que região e de que cidade você é?"}]},
]
cta = {"ini": ini("f5"), "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": -1, "fim": fim_capa, "html": f"USGS · {EID} · Limites de placas PB2002"},
    {"ini": inicio_shake, "fim": ini("f2"), "html": f"USGS ShakeMap · {EID}"},
    {"ini": ini("f2") - .06, "fim": ini("f3"), "html": "USGS · Profundidade do hipocentro · Corte esquemático"},
    {"ini": ini("f3") - .06, "fim": ini("f4"), "html": "NOAA / NTWC · Boletim n.º 1 de 03/12 · 08h03 BRT"},
    {"ini": ini("f4") - .06, "fim": DUR + 1, "html": "INEMA · inema.club"},
]

# ---------- legenda karaokê ----------
AM = "#FACC15"
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"alasca", "aleutas", "inema", "inemaclub", "regiao", "cidade", "brasilia"}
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
    "camera": camera, "vetor": vetor, "repetir": True,
    "pinos": pinos, "hero": hero, "paineis": paineis, "cta": cta,
    "fontes": fontes, "legenda": legenda, "ondas": ondas,
    "shake": shake, "placas": placas, "corte": corte,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s · {len(legenda)} blocos de legenda · {len(shake)} ShakeMaps")
