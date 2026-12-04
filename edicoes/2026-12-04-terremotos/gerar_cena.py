#!/usr/bin/env python3
"""Gera cena.js para a edição de 04/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/oficial"
DATA = "04/12/2026"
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
ADAK, UNALASKA, TOSYA, ALEUTAS, REPLICA, CHIAPAS, KAMCHATKA = (
    "us6000ufaf", "us6000ufjc", "us6000ufap", "us6000uee5", "us6000uee7", "us6000uei4", "us6000ue3p"
)
EVENTOS = {
    eid: json.loads((OFICIAL / f"{eid}.geojson").read_text())
    for eid in (ADAK, UNALASKA, TOSYA, ALEUTAS, REPLICA, CHIAPAS, KAMCHATKA)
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


mundo = {"lon": 197, "lat": 13}
adak = {"lon": 181.8, "lat": 51.8}
unalaska = {"lon": 193.2, "lat": 53.4}
tosya = local(TOSYA)
aleutas = {"lon": 177.8, "lat": 52.1}

troca_alasca = em("f2", "00h23")
troca_tosya = ini("f3")
troca_mundo = ini("f5") + 1.3
dia45_t = em("f5", "12")
troca_aleutas = ini("f6") + 1.35
alerta_t = em("f6", "alerta")
troca_semana = ini("f8")
camera = [
    k(0, adak, 5.0, 8),
    k(troca_alasca - .5, adak, 5.18, 8),
    k(troca_alasca + 1.05, unalaska, 5.58, 8),
    k(troca_tosya - .04, unalaska, 5.65, 8),
    k(troca_tosya, tosya, 7.3),
    k(ini("f5") - .15, tosya, 7.55),
    k(troca_mundo, mundo, 1.42),
    k(ini("f6") - .25, mundo, 1.48),
    k(troca_aleutas, aleutas, 5.12, 10),
    k(ini("f7"), aleutas, 5.23, 10),
    k(em("f7", "Kamchatka"), aleutas, 5.25),
    k(troca_semana - .05, mundo, 1.46),
    k(DUR, mundo, 1.56),
]
sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [
    {"ini": -2, "fim": troca_mundo},
    {"ini": ini("f6") + .4, "fim": troca_semana - .1},
]
placas = [{"ini": -2, "fim": DUR + 1}]


def onda(eid, a, b, cor, raio):
    return {"id": eid, **local(eid), "ini": a, "fim": b, "cor": cor, "raio": raio, "periodo": 2.4}


ondas = [
    onda(ADAK, -2, troca_alasca, [255, 119, 86], 245),
    onda(UNALASKA, troca_alasca + .9, fim("f2"), [255, 201, 89], 190),
    onda(TOSYA, troca_tosya, em("f3", "intensidade"), [255, 201, 89], 155),
    onda(ALEUTAS, troca_aleutas, alerta_t, [255, 119, 86], 240),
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
        (ADAK, ini("f2"), troca_alasca),
        (UNALASKA, em("f2", "Unalaska") - .3, fim("f2") + .2),
        (TOSYA, em("f3", "intensidade") - .35, fim("f4")),
        (ALEUTAS, troca_aleutas, alerta_t),
    )
]
corte = {
    "ini": ini("f7"), "fim": fim("f7"), "titulo": "ONDE COMEÇOU CADA TREMOR",
    "max_km": 250, "crosta_km": 35, "passo_km": 50,
    "predios": [],
    "marcas": [
        {"nome": f"{data} · {nome}", "mag": mag(eid), "prof": prof(eid), "x": x,
         "t": em("f7", nome) - .25, "cor": cor}
        for eid, nome, data, x, cor in (
            (ALEUTAS, "Aleutas", "30/11", 201, VERM),
            (CHIAPAS, "Chiapas", "30/11", 520, LAR),
            (KAMCHATKA, "Kamchatka", "28/11", 821, AZUL),
        )
    ],
}
sismos = [
    {"id": "dia", "ini": troca_mundo, "fim": dia45_t - .15, "dur": 2.4, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": dia45_t - .2, "fim": fim("f5") + .15, "dur": 1.5, "base": 7,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M4,5+"},
    {"id": "sem", "ini": troca_semana, "fim": ini("f10"), "dur": 2.6, "base": 5.5,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]


def pino(eid, nome, a, b):
    p = EVENTOS[eid]["properties"]
    return {"nome": nome, "sub": f"M {mag(eid)} · {round(prof(eid))} km · {hora(p['time'])} BRT",
            **local(eid), "ini": a, "fim": b, "h": 72}


pinos = [
    pino(ADAK, "EPICENTRO · ALEUTAS", -.5, troca_alasca),
    {"nome": "ADAK", "lon": 183.35, "lat": 51.88, "ini": -.5, "fim": troca_alasca, "h": 140},
    pino(UNALASKA, "SUL DE UNALASKA", troca_alasca + .95, fim("f2")),
    pino(TOSYA, "PERTO DE TOSYA", troca_tosya, fim("f4")),
    pino(ALEUTAS, "ILHAS ALEUTAS", troca_aleutas, fim("f6")),
]

hero = [{
    "ini": -1, "fim": min(fim("f1"), 6.1),
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:86px;margin-top:16px">MAGNITUDE {mag(ADAK)}</div>'
            '<div class="t4" style="font-size:38px">Ilhas Aleutas, Alasca · USGS</div>',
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
    itens(ini("f2"), troca_alasca, "AO LARGO DE ADAK · 03/12",
          [(ini("f2"), "07h59 · M 5,7 · 18 km de profundidade"),
           (em("f2", "03/12"), "08h03 · NOAA: sem tsunami esperado")],
          "USGS e NOAA / NTWC · Horário de Brasília"),
    painel(troca_alasca + .9, fim("f2"), "SUL DE UNALASKA · 04/12",
           EVENTOS[UNALASKA]["properties"]["mag"], 1, LAR,
           "MAGNITUDE", "00h23 BRT · 17,5 km de profundidade"),
    itens(troca_tosya, fim("f3"), "TOSYA, TURQUIA · 03/12",
          [(troca_tosya, "09h01 BRT · M 5,4"),
           (em("f3", "7"), "Até VII · Intensidade estimada")],
          "USGS ShakeMap · Contornos de intensidade"),
    itens(ini("f4"), fim("f4"), "MAGNITUDE E INTENSIDADE",
          [(em("f4", "magnitude"), "M 5,4 · Tamanho do terremoto"),
           (em("f4", "intensidade"), "Até VII · Tremor por local")],
          "USGS ShakeMap · Intensidade estimada"),
    painel(troca_mundo, dia45_t - .15, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "Coleta USGS · 04/12 às 04h BRT", dur=1.5),
    painel(dia45_t - .15, fim("f5"), "MUNDO · ÚLTIMAS 24 HORAS", len(DIA_45), 0, VERM,
           "DE M 4,5 OU MAIS", "Traços laranja · limites das placas tectônicas"),
    painel(troca_aleutas, alerta_t - .25, "ALEUTAS · 30/11", EVENTOS[ALEUTAS]["properties"]["mag"], 1, VERM,
           "MAIOR MAGNITUDE DA SEMANA", "00h07 BRT · USGS ShakeMap"),
    itens(alerta_t - .25, fim("f6"), "TSUNAMI · BOLETINS DE 30/11",
          [(alerta_t, "00h14 · Alerta emitido"),
           (em("f6", "aviso"), "01h15 · Alerta rebaixado a aviso"),
           (em("f6", "cancelado"), "02h00 · Aviso cancelado")],
          "NOAA / NTWC · Horário de Brasília"),
    {"ini": troca_semana, "fim": fim("f8"), "k": f"7 DIAS · {len(SEM)} DE M 4,5+ · {len(SEM_60)} DE M 6+",
     "ranking": {"itens": [{"nome": nomes_sem[f["id"]], "v": f["properties"]["mag"]} for f in SEM_60],
                 "cor": LAR, "cor_top": VERM, "dec": 1, "ini": troca_semana, "dur": 1.3},
     "l": "Magnitude no catálogo do USGS · até 04/12"},
    itens(ini("f9"), fim("f9"), "DE ONDE VOCÊ ASSISTE?",
          [(ini("f9"), "De que região e de que cidade você é?")]),
]
cta = {"ini": ini("f10"), "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes_texto = [
    "USGS · 24 h · Alasca · us6000ufaf",
    "USGS · Alasca · NOAA / NTWC · Boletim de 03/12",
    "USGS ShakeMap · Tosya · us6000ufap",
    "USGS ShakeMap · Intensidade por local",
    "USGS · Catálogo de 24 h · Limites de placas PB2002",
    "USGS e NOAA / NTWC · Boletins de 30/11",
    "USGS · Corte esquemático · profundidades dos hipocentros",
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
LUGAR = {"alasca", "aleutas", "mexico", "chiapas", "kamchatka", "adak", "unalaska", "tosya", "turquia",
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
