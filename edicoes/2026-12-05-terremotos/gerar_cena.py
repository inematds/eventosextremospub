#!/usr/bin/env python3
"""Gera cena.js para a edição de 05/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/oficial"
DATA = "05/12/2026"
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
    if not eventos:
        return []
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
FIJI, DORSAL, ALEUTAS, CHIAPAS, KAMCHATKA, REPLICA = (
    "us6000ufsm", "us6000ufvn", "us6000uee5", "us6000uei4", "us6000ue3p", "us6000uee7"
)
EVENTOS = {
    eid: json.loads((OFICIAL / f"{eid}.geojson").read_text())
    for eid in (FIJI, DORSAL, ALEUTAS, CHIAPAS, KAMCHATKA, REPLICA)
}
VERM, LAR, AZUL = "#ff554a", "#ffac45", "#5ec8ff"


def local(eid):
    lon, lat, _ = EVENTOS[eid]["geometry"]["coordinates"]
    return {"lon": lon360(lon), "lat": lat}


def mag(eid):
    return f"{EVENTOS[eid]['properties']['mag']:.1f}".replace(".", ",")


def prof(eid):
    return EVENTOS[eid]["geometry"]["coordinates"][2]


def pino(eid, nome, a, b, altura=72):
    p = EVENTOS[eid]["properties"]
    profundidade = f"{prof(eid):g}".replace(".", ",")
    return {"nome": nome, "sub": f"M {mag(eid)} · {profundidade} km · {hora(p['time'])} BRT",
            **local(eid), "ini": a, "fim": b, "h": altura}


def k(t, centro, zoom):
    return {"t": round(t, 3), **centro, "zoom": zoom, "pitch": 0}


fiji = {"lon": 178.5, "lat": -19.8}
dorsal = local(DORSAL)
aleutas = {"lon": 177.8, "lat": 52.1}
chiapas = local(CHIAPAS)
mundo = {"lon": 198, "lat": 10}
mundo_rank = {"lon": 195, "lat": 23}

t_dorsal = ini("f3")
t_corte = ini("f4")
t_mmi = ini("f5")
t_shake = em("f5", "Aqui")
t_panorama = ini("f6")
t_45 = em("f6", "9")
t_aleutas = ini("f7")
t_noaa = em("f7", "NOAA")
t_chiapas = ini("f8")
t_ranking = em("f8", "catálogo")
t_pergunta = ini("f9")

camera = [
    k(0, fiji, 5.2),
    k(t_dorsal - .06, fiji, 5.48),
    k(t_dorsal, dorsal, 5.35),
    k(t_corte, dorsal, 5.58),
    k(t_mmi - .1, dorsal, 5.58),
    k(t_shake - .3, dorsal, 5.65),
    k(t_shake + 1.0, dorsal, 6.2),
    k(t_panorama - .05, dorsal, 6.35),
    k(t_panorama, mundo, .98),
    k(t_aleutas - .05, mundo, 1.12),
    k(t_aleutas, aleutas, 5.0),
    k(t_chiapas - .05, aleutas, 5.28),
    k(t_chiapas, chiapas, 6.25),
    k(t_ranking - .05, chiapas, 6.45),
    k(t_ranking, mundo_rank, 1.05),
    k(DUR, mundo_rank, 1.12),
]
sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": -2, "fim": t_panorama}, {"ini": t_aleutas - .3, "fim": t_ranking}]
placas = [{"ini": -2, "fim": DUR + 1}]


def onda(eid, a, b, cor, raio):
    return {"id": eid, **local(eid), "ini": a, "fim": b, "cor": cor, "raio": raio, "periodo": 2.4}


ondas = [
    onda(FIJI, -2, t_dorsal, [255, 201, 89], 185),
    onda(DORSAL, t_dorsal, t_corte, [94, 200, 255], 190),
    onda(ALEUTAS, t_aleutas, t_noaa, [255, 119, 86], 240),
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


# Fiji não tem isolinhas no arquivo oficial. As ondas são esquemáticas.
shake = [
    {"id": eid, "ini": a, "fim": b, "linhas": contornos(eid), "passo": .3}
    for eid, a, b in (
        (DORSAL, t_shake, t_panorama),
        (ALEUTAS, t_aleutas + .65, t_noaa),
        (CHIAPAS, t_chiapas + .45, t_ranking),
    )
]
corte = {
    "ini": t_corte, "fim": t_mmi, "titulo": "PROFUNDIDADE DO HIPOCENTRO",
    "max_km": 600, "crosta_km": 35, "passo_km": 100,
    "predios": [],
    "marcas": [
        {"nome": nome, "mag": mag(eid), "prof": prof(eid), "x": x,
         "t": tempo, "cor": cor}
        for eid, nome, x, tempo, cor in (
            (FIJI, "04/12 · Fiji", 330, t_corte + .2, LAR),
            (DORSAL, "05/12 · Dorsal", 755, t_corte + 1.55, AZUL),
        )
    ],
}
sismos = [
    {"id": "dia", "ini": t_panorama, "fim": t_45, "dur": 3.4, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": t_45 - .12, "fim": t_aleutas, "dur": 1.15, "base": 8,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M4,5+"},
    {"id": "sem", "ini": t_ranking - .08, "fim": t_pergunta, "dur": 2.45, "base": 5.5,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]

pinos = [
    pino(FIJI, "REGIÃO DE FIJI", -.7, t_dorsal, 90),
    pino(DORSAL, "DORSAL DO PACÍFICO LESTE", t_dorsal, t_corte),
    pino(DORSAL, "EPICENTRO NO OCEANO", t_mmi, t_panorama, 135),
    pino(ALEUTAS, "ILHAS ALEUTAS", t_aleutas, t_chiapas, 100),
    pino(CHIAPAS, "CHIAPAS, MÉXICO", t_chiapas, t_ranking, 100),
]

hero = [{
    "ini": -1, "fim": min(fim("f1"), 5.25),
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:86px;margin-top:16px">MAGNITUDE {mag(FIJI)}</div>'
            '<div class="t4" style="font-size:38px">Região de Fiji · USGS</div>',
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


nomes_sem = {
    ALEUTAS: "30/11 · Aleutas", CHIAPAS: "30/11 · Chiapas", KAMCHATKA: "28/11 · Kamchatka",
    FIJI: "04/12 · Fiji", DORSAL: "05/12 · Dorsal", REPLICA: "30/11 · Réplica",
}
paineis = [
    painel(em("f1", "profundidade") - .5, t_dorsal, "FIJI · 04/12", prof(FIJI), 0, LAR,
           "KM DE PROFUNDIDADE", "Maior magnitude da janela de 24 h · USGS"),
    painel(t_dorsal + .1, t_corte, "DORSAL DO PACÍFICO LESTE · 05/12",
           prof(DORSAL), 0, AZUL, "KM DE PROFUNDIDADE", "02h49 BRT · Magnitude 6,1 · USGS"),
    itens(t_mmi, t_shake, "MAGNITUDE E INTENSIDADE",
          [(t_mmi, "Magnitude 6,1 · Tamanho do sismo"),
           (em("f5", "varia"), "Intensidade · Varia de um lugar para outro")],
          "Dorsal do Pacífico Leste · USGS"),
    itens(t_shake, t_panorama, "SHAKEMAP · DORSAL DO PACÍFICO LESTE",
          [(t_shake, "Linhas · Intensidade estimada no oceano")],
          "USGS · Contornos oficiais na escala Mercalli modificada"),
    painel(t_panorama, t_45, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · De 04/12 às 04h a 05/12 às 04h BRT", dur=1.2),
    painel(t_45, t_aleutas, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA_45), 0, VERM,
           "DE M 4,5 OU MAIS", "Traços laranja · Limites das placas tectônicas"),
    painel(t_aleutas, t_noaa, "ALEUTAS · 30/11", EVENTOS[ALEUTAS]["properties"]["mag"], 1, VERM,
           "MAIOR MAGNITUDE DA SEMANA", "00h07 BRT · Contornos oficiais do ShakeMap"),
    itens(t_noaa, t_chiapas, "ALEUTAS · BOLETINS DE 30/11",
          [(t_noaa, "00h14 · Alerta de tsunami emitido"),
           (em("f7", "aviso"), "01h15 · Alerta reduzido a aviso"),
           (em("f7", "cancelado"), "02h00 · Aviso cancelado")],
          "NOAA / NTWC · Horário de Brasília"),
    itens(t_chiapas, t_ranking, "CHIAPAS · 30/11",
          [(t_chiapas, "M 6,8 · 138,61 km de profundidade")],
          "10h36 BRT · USGS ShakeMap · Intensidade estimada"),
    {"ini": t_ranking, "fim": t_pergunta, "k": f"7 DIAS · {len(SEM)} DE M 4,5+ · {len(SEM_60)} DE M 6+",
     "ranking": {"itens": [{"nome": nomes_sem[f["id"]], "v": f["properties"]["mag"]} for f in SEM_60],
                 "cor": LAR, "cor_top": VERM, "dec": 1, "ini": t_ranking, "dur": 1.05},
     "l": "USGS · 28/11 a 05/12 · Até as 04h BRT"},
    itens(t_pergunta, fim("f9"), "DE ONDE VOCÊ ASSISTE?",
          [(t_pergunta, "De que região e de que cidade você é?")]),
]
cta = {"ini": ini("f10"), "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes_texto = [
    "USGS · Região de Fiji · us6000ufsm",
    "USGS · Região de Fiji · Ondas esquemáticas",
    "USGS · Dorsal do Pacífico Leste · Ondas esquemáticas",
    "USGS · Corte esquemático · Profundidade em escala",
    "USGS ShakeMap · Contornos modelados · us6000ufvn",
    "USGS · Catálogo de 24 h · Placas PB2002",
    "USGS e NOAA / NTWC · Boletins de 30/11",
    "USGS · ShakeMap Chiapas e catálogo dos últimos 7 dias",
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
LUGAR = {"alasca", "aleutas", "mexico", "chiapas", "fiji", "dorsal", "pacifico", "hipocentro", "epicentro",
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
