#!/usr/bin/env python3
"""Gera cena.js para a edição de 03/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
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
PASCOA, TOBELO, TOBELO_ANT, ALEUTAS, REPLICA, CHIAPAS, KAMCHATKA = (
    "us6000uf91", "us6000uf62", "us6000uf3p", "us6000uee5", "us6000uee7", "us6000uei4", "us6000ue3p"
)
EVENTOS = {
    eid: json.loads((OFICIAL / f"{eid}.geojson").read_text())
    for eid in (PASCOA, TOBELO, TOBELO_ANT, ALEUTAS, REPLICA, CHIAPAS, KAMCHATKA)
}
VERM, LAR, AZUL = "#ff554a", "#ffac45", "#5ec8ff"


def local(eid):
    lon, lat, _ = EVENTOS[eid]["geometry"]["coordinates"]
    return {"lon": lon360(lon), "lat": lat}


def mag(eid):
    return f"{EVENTOS[eid]['properties']['mag']:.1f}".replace(".", ",")


def prof(eid):
    return EVENTOS[eid]["geometry"]["coordinates"][2]


def k(t, centro, zoom, pitch=0):
    return {"t": round(t, 3), **centro, "zoom": zoom, "pitch": pitch}


mundo = {"lon": 199, "lat": 13}
pascoa = {"lon": 254.6, "lat": -32.5}
tobelo = {"lon": 127.0, "lat": 2.65}
aleutas = {"lon": 177.1, "lat": 51.8}
camera = [
    k(0, pascoa, 3.3),
    k(ini("f2"), pascoa, 3.45),
    k(fim("f2") - .45, {"lon": 250, "lat": -32.5}, 3.75),
    k(ini("f3") + 1.4, tobelo, 5.85, 10),
    k(fim("f3") - .3, tobelo, 6.05, 10),
    k(ini("f4") + 1.5, mundo, 1.43),
    k(fim("f4") - .5, mundo, 1.48),
    k(ini("f5") + 1.45, aleutas, 5.2, 12),
    k(ini("f6"), aleutas, 5.35),
    k(fim("f6") - .25, aleutas, 5.45),
    k(ini("f7") + 1.7, local(CHIAPAS), 5.95),
    k(fim("f8") - .5, local(CHIAPAS), 6.1),
    k(ini("f9") + 1.5, mundo, 1.43),
    k(DUR, mundo, 1.53),
]
sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [
    {"ini": -2, "fim": ini("f4") + 1.5},
    {"ini": ini("f5") + .9, "fim": ini("f9") + 1.4},
]
placas = [{"ini": -2, "fim": DUR + 1}]


def onda(eid, a, b, cor, raio):
    return {"id": eid, **local(eid), "ini": a, "fim": b, "cor": cor, "raio": raio, "periodo": 2.4}


hora_pascoa = hora(EVENTOS[PASCOA]["properties"]["time"])
replica_t = em("f5", "réplica")
tobelo_t = em("f3", "5,4")
pager_t = em("f8", "2,4")
dia45_t = em("f4", "16")
ondas = [
    onda(PASCOA, -2, fim("f2"), [255, 119, 86], 430),
    onda(TOBELO_ANT, ini("f3") + 1.4, tobelo_t, [255, 201, 89], 100),
    onda(TOBELO, tobelo_t, fim("f3"), [255, 117, 77], 155),
    onda(ALEUTAS, ini("f5") + 1.4, fim("f5"), [255, 119, 86], 240),
    onda(REPLICA, replica_t, fim("f5"), [255, 203, 84], 140),
]


def contornos(eid):
    dados = json.loads((OFICIAL / f"{eid}_mmi.json").read_text())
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
                "p": [[round(lon360(lon), 4), round(lat, 4)] for lon, lat in segmento],
            })
    return linhas


shake = [
    {"id": eid, "ini": a, "fim": b, "linhas": contornos(eid), "passo": .19}
    for eid, a, b in (
        (PASCOA, ini("f2") + .5, fim("f2")),
        (TOBELO, tobelo_t + .25, fim("f3")),
        (ALEUTAS, ini("f5") + 1.45, replica_t),
        (CHIAPAS, ini("f8"), fim("f8")),
    )
]
corte = {
    "ini": ini("f7"), "fim": fim("f7"), "titulo": "ONDE COMEÇOU CADA TREMOR",
    "max_km": 250, "crosta_km": 35, "passo_km": 50,
    "predios": [],
    "marcas": [
        {"nome": f"{data} · {nome}", "mag": mag(eid), "prof": prof(eid), "x": x,
         "t": em("f7", nome) - .15, "cor": cor}
        for eid, nome, data, x, cor in (
            (ALEUTAS, "Aleutas", "30/11", 204, VERM),
            (CHIAPAS, "Chiapas", "30/11", 534, LAR),
            (KAMCHATKA, "Kamchatka", "28/11", 850, AZUL),
        )
    ],
}
sismos = [
    {"id": "dia", "ini": ini("f4") + 1.45, "fim": dia45_t - .22, "dur": 2.7, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": dia45_t - .2, "fim": fim("f4") + .15, "dur": 1.6, "base": 7,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M4,5+"},
    {"id": "sem", "ini": ini("f9") + 1.25, "fim": ini("f11") + .5, "dur": 2.6, "base": 5.5,
     "dados": pontos(SEM)},
]


def pino(eid, nome, a, b):
    p = EVENTOS[eid]["properties"]
    return {"nome": nome, "sub": f"M {mag(eid)} · {round(prof(eid))} km · {hora(p['time'])} BRT",
            **local(eid), "ini": a, "fim": b, "h": 72}


pinos = [
    pino(PASCOA, "SUDESTE DA ILHA DE PÁSCOA", -.5, fim("f2") - .2),
    {"nome": "ILHA DE PÁSCOA", "sub": "REFERÊNCIA GEOGRÁFICA", "lon": 250.65, "lat": -27.12,
     "ini": -.5, "fim": fim("f2") - .25, "h": 106},
    pino(TOBELO_ANT, "PERTO DE TOBELO", ini("f3") + 1.5, tobelo_t),
    pino(TOBELO, "PERTO DE TOBELO", tobelo_t, fim("f3")),
    pino(ALEUTAS, "ILHAS ALEUTAS", ini("f5") + 1.5, replica_t),
    pino(REPLICA, "RÉPLICA · ALEUTAS", replica_t, fim("f5")),
    pino(ALEUTAS, "ILHAS ALEUTAS", ini("f6"), fim("f6")),
    pino(CHIAPAS, "CHIAPAS, MÉXICO", ini("f8"), fim("f8")),
]

hero = [{
    "ini": -1, "fim": min(fim("f1"), 6.1),
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:86px;margin-top:16px">MAGNITUDE {mag(PASCOA)}</div>'
            '<div class="t4" style="font-size:38px">A sudeste da Ilha de Páscoa · USGS</div>',
}]


def painel(a, b, titulo, numero, dec, cor, unidade, linha, dur=.0):
    return {
        "ini": a, "fim": b, "k": titulo, "l": linha,
        "contador": {"de": numero if not dur else 0, "ate": numero, "dec": dec, "ini": a,
                     "dur": dur or .1, "cor": cor, "unid": unidade},
    }


def itens(a, b, titulo, linhas, rodape=""):
    return {"ini": a, "fim": b, "k": titulo, "l": rodape,
            "itens": [{"t": tempo, "txt": texto} for tempo, texto in linhas]}


nomes_sem = {ALEUTAS: "30/11 · Aleutas", CHIAPAS: "30/11 · Chiapas",
             KAMCHATKA: "28/11 · Kamchatka", REPLICA: "30/11 · Réplica"}
paineis = [
    painel(ini("f2"), fim("f2"), "SUDESTE DA ILHA DE PÁSCOA", prof(PASCOA), 0, AZUL,
           "KM DE PROFUNDIDADE", f"{hora_pascoa} BRT · ShakeMap no oceano"),
    itens(ini("f3") + 1.25, fim("f3"), "INDONÉSIA · 02/12",
          [(ini("f3") + 1.25, "12h59 · M 5,2"), (tobelo_t, "17h07 · M 5,4")],
          "Abalos a noroeste de Tobelo · BRT"),
    painel(ini("f4") + 1.15, dia45_t - .21, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "Coleta USGS · 03/12 às 04h BRT", dur=1.9),
    painel(dia45_t - .2, fim("f4"), "MUNDO · ÚLTIMAS 24 HORAS", len(DIA_45), 0, VERM,
           "DE M 4,5 OU MAIS", "Em laranja · limites das placas tectônicas", dur=.55),
    painel(ini("f5") + 1.45, replica_t, "ALEUTAS · 30/11", EVENTOS[ALEUTAS]["properties"]["mag"], 1, VERM,
           "MAGNITUDE", "00h07 BRT · ShakeMap do abalo principal"),
    painel(replica_t, fim("f5"), "ALEUTAS · 30/11", EVENTOS[REPLICA]["properties"]["mag"], 1, LAR,
           "MAGNITUDE", "Réplica · 00h12 BRT"),
    itens(ini("f6"), fim("f6"), "TSUNAMI · BOLETINS DE 30/11",
          [(em("f6", "00h14"), "00h14 · Alerta emitido"),
           (em("f6", "02h00"), "02h00 · Aviso cancelado")],
          "National Tsunami Warning Center · BRT"),
    itens(ini("f8"), pager_t - .3, "CHIAPAS · USGS SHAKEMAP",
          [(ini("f8"), "M 6,8 · Magnitude do abalo"),
           (em("f8", "intensidade"), "Contornos · intensidade estimada")]),
    painel(pager_t - .3, fim("f8"), "CHIAPAS · ESTIMATIVA USGS PAGER", 2.4, 1, LAR,
           "MILHÕES DE PESSOAS", "Exposição estimada a tremor leve ou moderado"),
    {"ini": ini("f9") + 1.35, "fim": ini("f10") - .2, "k": f"7 DIAS · {len(SEM)} DE M 4,5+ · {len(SEM_60)} DE M 6+",
     "ranking": {"itens": [{"nome": nomes_sem[f["id"]], "v": f["properties"]["mag"]} for f in SEM_60],
                 "cor": LAR, "cor_top": VERM, "dec": 1, "ini": ini("f9") + 1.45, "dur": 1.2},
     "l": "Magnitude no catálogo do USGS · até 03/12"},
    itens(ini("f10"), fim("f10"), "DE ONDE VOCÊ ASSISTE?",
          [(ini("f10"), "De que região e de que cidade você é?")]),
]
cta = {"ini": ini("f11"), "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes_texto = [
    "USGS · Pacífico Sul · us6000uf91",
    "USGS ShakeMap · Contornos estimados no oceano",
    "USGS · Indonésia · us6000uf3p e us6000uf62 · ShakeMap",
    "USGS · Catálogo de 24 h · Limites de placas PB2002",
    "USGS · Aleutas · us6000uee5 e us6000uee7 · ShakeMap",
    "NOAA / NTWC · Boletins de 30/11",
    "USGS · Corte esquemático · profundidades dos hipocentros",
    "USGS ShakeMap e PAGER · Chiapas · us6000uei4",
    "USGS · Catálogo dos últimos 7 dias",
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
LUGAR = {"alasca", "aleutas", "mexico", "chiapas", "kamchatka", "pascoa", "tobelo", "indonesia",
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
