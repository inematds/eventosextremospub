#!/usr/bin/env python3
"""Gera cena.js para a edição de 02/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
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
        if n(palavra) == n(p["w"]):
            achou += 1
            if achou == k:
                return p["t"]
    raise KeyError(f"{fid}: '{palavra}' não encontrada em: " + " ".join(p["w"] for p in FALA[fid]["palavras"]))


ini = lambda fid: FALA[fid]["ini"]
fim = lambda fid: FALA[fid]["fim"]
DUR = round(fim(T[-1]["id"]) + 1.4, 2)

def carregar(nome):
    return json.loads((BR / nome).read_text())


def hora(ms):
    brasilia = dt.timezone(dt.timedelta(hours=-3))
    return dt.datetime.fromtimestamp(ms / 1000, brasilia).strftime("%d/%m %H:%M")


def lon360(lon):
    return lon % 360


def catalogo(nome):
    eventos = carregar(nome)["features"]
    return sorted(
        (f for f in eventos if f["properties"]["type"] == "earthquake"),
        key=lambda f: f["properties"]["time"],
    )


def pontos(eventos):
    primeiro = eventos[0]["properties"]["time"]
    ultimo = eventos[-1]["properties"]["time"]
    return [
        {
            "p": [round(lon360(lon), 3), round(lat, 3)],
            "m": f["properties"]["mag"] or 0,
            "prof": round(prof, 1),
            "tr": round((f["properties"]["time"] - primeiro) / max(1, ultimo - primeiro), 4),
            "h": hora(f["properties"]["time"]),
        }
        for f in eventos
        for lon, lat, prof in [f["geometry"]["coordinates"]]
    ]


DIA = catalogo("usgs_all_day.geojson")
SEM = catalogo("usgs_4.5_week.geojson")
DIA_45 = [f for f in DIA if (f["properties"]["mag"] or 0) >= 4.5]
SEM_60 = sorted(
    (f for f in SEM if (f["properties"]["mag"] or 0) >= 6),
    key=lambda f: -f["properties"]["mag"],
)
assert (len(DIA), len(DIA_45), len(SEM), len(SEM_60)) == (255, 18, 110, 4)

NAN = "aka2026xuzgkh"
POINT = "aka2026xvdqji"
VAN = "us6000uezw"
EVENTOS = {eid: carregar(f"{eid}.geojson") for eid in (NAN, POINT, VAN)}
VERM, LAR, AZUL = "#ff3b30", "#ff9500", "#5ec8ff"


def local(eid):
    lon, lat, _ = EVENTOS[eid]["geometry"]["coordinates"]
    return {"lon": lon360(lon), "lat": lat}


def contornos(eid):
    linhas = []
    for f in carregar(f"{eid}_cont_mmi.json")["features"]:
        cor_hex = f["properties"]["color"]
        cor = [int(cor_hex[i:i + 2], 16) for i in (1, 3, 5)]
        assert f["geometry"]["type"] == "MultiLineString"
        for segmento in f["geometry"]["coordinates"]:
            linhas.append({
                "mmi": f["properties"]["value"],
                "cor": cor,
                "p": [[round(lon360(lon), 4), round(lat, 4)] for lon, lat in segmento],
            })
    return linhas


# Câmera regional nas duas cidades e em Vanuatu. O panorama situa os eventos no Pacífico.
ALASCA = {"lon": 208.6, "lat": 60.4, "zoom": 5.3}
MUNDO = {"lon": 194, "lat": 12, "zoom": 1.48}


def k(t, local, zoom=None, pitch=0):
    return {"t": round(t, 3), **local, "zoom": zoom if zoom is not None else local["zoom"], "pitch": pitch}


camera = [
    k(0, ALASCA),
    k(ini("f2"), ALASCA),
    k(ini("f2") + 1.7, local(NAN), 6.15, 18),
    k(fim("f2") - .15, local(NAN), 6.35, 18),
    k(ini("f3") + 1.6, local(POINT), 6.65, 16),
    k(ini("f4"), local(POINT), 6.8, 8),
    k(fim("f4") - .1, local(POINT), 7, 8),
    k(ini("f5") + 1.8, local(VAN), 5.65, 20),
    k(ini("f6") + .25, local(VAN), 5.8, 20),
    k(fim("f6") - .25, local(VAN), 5.8, 20),
    k(ini("f7") + 1.55, MUNDO),
    k(DUR, MUNDO),
]
sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129], "tint": [165, 177, 200]}
vetor = [{"ini": ini("f2") - .7, "fim": ini("f7") + 2.2}]


def onda(eid, a, b, cor, raio):
    return {"id": f"{eid}-{a:.2f}", **local(eid), "ini": a, "fim": b, "cor": cor, "raio": raio, "periodo": 1.9}


ondas = [
    onda(NAN, -1, ini("f2"), [255, 104, 75], 125),
    onda(POINT, -.6, ini("f2"), [255, 206, 76], 100),
    onda(NAN, ini("f2") + 1.15, fim("f2"), [255, 120, 75], 145),
    onda(POINT, ini("f3") + 1.15, fim("f3"), [255, 179, 73], 145),
    onda(VAN, ini("f5") + 1.6, fim("f5"), [255, 179, 73], 155),
]

shake = [
    {"id": NAN, "ini": em("f2", "900") - 1.55, "fim": fim("f2"), "linhas": contornos(NAN), "passo": .19},
    {"id": POINT, "ini": ini("f4"), "fim": fim("f4"), "linhas": contornos(POINT), "passo": .23},
]
placas = [{"ini": -1, "fim": ini("f2")}, {"ini": ini("f5") + 1.4, "fim": fim("f5")}, {"ini": ini("f7"), "fim": DUR + 1}]
corte = {
    "ini": ini("f6"), "fim": fim("f6"), "titulo": "ONDE COMEÇOU O TREMOR",
    "max_km": 300, "crosta_km": 35, "passo_km": 50,
    "predios": [[130, 39, 94], [454, 50, 75], [514, 60, 115], [903, 57, 80], [970, 54, 128]],
    "marcas": [
        {"nome": "ANCHORAGE", "mag": "4,8", "prof": EVENTOS[POINT]["geometry"]["coordinates"][2],
         "x": 315, "t": em("f6", "Anchorage") - .15, "cor": VERM, "forca": .75},
        {"nome": "VANUATU", "mag": "5,3", "prof": EVENTOS[VAN]["geometry"]["coordinates"][2],
         "x": 735, "t": em("f6", "Vanuatu") - .2, "cor": LAR, "forca": .60},
    ],
}
sismos = [
    {"id": "dia", "ini": ini("f7") + 1.25, "fim": em("f7", "18") - .25, "dur": 2.6, "base": 5.5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": em("f7", "18") - .2, "fim": fim("f7") + .3, "dur": 1.75, "base": 7,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M4,5+"},
    {"id": "sem", "ini": ini("f8"), "fim": fim("f8"), "dur": 3, "base": 5.5,
     "dados": pontos(SEM), "relogio": "USGS · 7 DIAS · M4,5+"},
]


def pino(eid, nome, a, b):
    f = EVENTOS[eid]
    p = f["properties"]
    mag = f"{p['mag']:.1f}".replace(".", ",")
    prof = round(f["geometry"]["coordinates"][2])
    return {"nome": nome, "sub": f"M {mag} · {prof} km · {hora(p['time'])}",
            **local(eid), "ini": a, "fim": b, "h": 95}


pinos = [
    pino(NAN, "NANWALEK", -.8, ini("f2")),
    pino(POINT, "POINT MACKENZIE", -.8, ini("f2")),
    pino(NAN, "NANWALEK", ini("f2") + 1.65, fim("f2")),
    pino(POINT, "POINT MACKENZIE", ini("f3") + 1.65, fim("f4")),
    pino(VAN, "VANUATU", ini("f5") + 1.65, fim("f5")),
]

hero = [{
    "ini": 0, "fim": min(fim("f1"), 5.5),
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            '<div class="t2" style="color:#FACC15;font-size:91px;margin-top:16px">2 ABALOS<br>NO ALASCA</div>'
            '<div class="t4" style="font-size:38px">Em pouco mais de 2 horas · USGS</div>',
}]


def painel(fid, palavra, numero, dec, cor, unidade, titulo, linha, a=None, b=None):
    t = em(fid, palavra)
    inicio = max(ini(fid), t - .75)
    fixo = unidade != "TREMORES"
    revelar = min(ini(fid) + 1.25, inicio) if fixo else inicio
    return {
        "ini": round(a if a is not None else revelar, 3),
        "fim": round(b if b is not None else fim(fid), 3),
        "k": titulo,
        "contador": {"de": numero if fixo else 0, "ate": numero, "dec": dec,
                     "ini": round(inicio, 3), "dur": max(.2, t - inicio), "cor": cor, "unid": unidade},
        "l": linha,
    }


paineis = [
    painel("f2", "5,2", 5.2, 1, VERM, "MAGNITUDE", "PERTO DE NANWALEK", "01/12 · 23h57 no horário de Brasília",
           b=em("f2", "900") - .7),
    painel("f2", "900", 900, 0, "#fff", "RELATOS", "NANWALEK · USGS", "Respostas a “Você sentiu?”",
           a=em("f2", "900") - .69),
    painel("f3", "4,8", 4.8, 1, LAR, "MAGNITUDE", "PERTO DE POINT MACKENZIE", "02/12 · 02h09 no horário de Brasília",
           b=em("f3", "2.671") - .55),
    painel("f3", "2.671", 2671, 0, "#fff", "RELATOS", "POINT MACKENZIE · USGS", "Respostas a “Você sentiu?”",
           a=em("f3", "2.671") - .54),
    {"ini": ini("f4"), "fim": fim("f4"), "k": "POINT MACKENZIE · SHAKEMAP",
     "itens": [{"t": em("f4", "IV"), "txt": "IV · Tremor leve"}],
     "l": "Intensidade máxima estimada na escala Mercalli"},
    painel("f5", "5,3", 5.3, 1, LAR, "MAGNITUDE", "VANUATU · MAIOR EM 24 HORAS", "02/12 · 03h02 no horário de Brasília",
           b=em("f5", "243") - .7),
    painel("f5", "243", 243, 0, AZUL, "KM DE FUNDO", "VANUATU · HIPOCENTRO", "Profundidade no catálogo USGS",
           a=em("f5", "243") - .69),
    painel("f7", "255", 255, 0, "#fff", "TREMORES", "MUNDO · ÚLTIMAS 24 HORAS", "Coleta de 02/12 às 04h de Brasília",
           b=em("f7", "18") - .45),
    painel("f7", "18", 18, 0, VERM, "TREMORES", "MAGNITUDE 4,5 OU MAIS", "Mapa com os 18 epicentros do recorte",
           a=em("f7", "18") - .44),
    {"ini": ini("f8") + .35, "fim": fim("f8"), "k": "7 DIAS · 110 DE M 4,5+ · 4 DE M 6+",
     "ranking": {
         "itens": [
             {"nome": nome, "v": f["properties"]["mag"]}
             for nome, f in zip(("30/11 · Aleutas", "30/11 · Chiapas", "28/11 · Kamchatka", "30/11 · Aleutas (réplica)"), SEM_60)
         ],
         "cor": LAR, "cor_top": VERM, "dec": 1, "ini": em("f8", "4"), "dur": 1.2,
     }, "l": "No mapa, pontos maiores indicam maior magnitude"},
    {"ini": ini("f9"), "fim": fim("f9"), "k": "DE ONDE VOCÊ ASSISTE?",
     "itens": [{"t": em("f9", "região"), "txt": "De que região e de que cidade você é?"}]},
]
cta = {"ini": ini("f10"), "fim": DUR + .35, "a": "APRENDA IA", "b": "inema.club"}

fontes_texto = [
    "USGS · Nanwalek e Point MacKenzie · horário de Brasília",
    "USGS · Nanwalek · aka2026xuzgkh · ShakeMap",
    "USGS · Point MacKenzie · aka2026xvdqji · Did You Feel It?",
    "USGS ShakeMap · Contornos de intensidade estimada",
    "USGS · Vanuatu · us6000uezw · 02/12",
    "USGS · Corte esquemático com profundidades do catálogo",
    "USGS · Catálogo de 24 h · Coleta 02/12 às 04h",
    "USGS · Catálogo de 7 dias · Limites de placas PB2002",
    "INEMA · inema.club",
    "INEMA · inema.club",
]
fontes = [
    {"ini": ini(t["id"]), "fim": DUR + 1 if t is T[-1] else fim(t["id"]), "html": fonte}
    for t, fonte in zip(T, fontes_texto)
]
# ---------- legenda karaokê ----------
AM = "#FACC15"
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"alasca", "aleutas", "mexico", "chiapas", "kamchatka", "vanuatu", "anchorage", "nanwalek", "mackenzie",
         "inema", "inemaclub", "regiao", "cidade", "brasilia"}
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
    "fontes": fontes, "legenda": legenda, "sismos": sismos, "ondas": ondas,
    "shake": shake, "placas": placas, "corte": corte,
}
(AQUI / "cena.js").write_text("window.CENA=" + json.dumps(C, ensure_ascii=False) + ";")
print(f"cena.js: {DUR}s · {len(legenda)} blocos de legenda · {len(shake)} ShakeMaps")
