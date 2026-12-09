#!/usr/bin/env python3
"""Gera cena.js para a edição de 09/12, no motor-sismo com GEO=geo-mundo.js.
--canto (ou --avatar) usa as marcações em avatar/tempos.json.
"""
import datetime as dt, difflib, json, re, sys, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BR = AQUI / "pesquisa/bruto"
OFICIAL = AQUI / "pesquisa/detalhes"
DATA = "09/12/2026"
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
ATTU = "us6000uh2w"
BOLIVIA = "us6000ugyx"
VENEZUELA = "us6000uh5u"
FIJI = "us6000ufsm"
DORSAL = "us6000ufvn"
TOSYA = "us6000ufap"
EVENTOS = {
    eid: json.loads((OFICIAL / f"{eid}.json").read_text())
    for eid in (ATTU, BOLIVIA, VENEZUELA, FIJI, DORSAL, TOSYA)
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


def onda(eid, a, b, cor, raio):
    return {"id": eid, **local(eid), "ini": a, "fim": b, "cor": cor,
            "raio": raio, "periodo": 2.4}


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


def painel(a, b, titulo, numero, dec, cor, unidade, linha, dur=0):
    return {
        "ini": a, "fim": b, "k": titulo, "l": linha,
        "contador": {"de": numero if not dur else 0, "ate": numero, "dec": dec, "ini": a,
                     "dur": dur or .1, "cor": cor, "unid": unidade},
    }


def itens(a, b, titulo, linhas, rodape=""):
    return {"ini": a, "fim": b, "k": titulo, "l": rodape,
            "itens": [{"t": tempo, "txt": texto} for tempo, texto in linhas]}


attu = ini("f2")
shake_attu = ini("f3")
noaa = em("f3", "19h21")
panorama = ini("f4")
total_dia = max(panorama, em("f4", "262") - 1)
m45 = max(total_dia, em("f4", "7") - 1)
bolivia = ini("f5")
venezuela = em("f5", "madrugada")
semana = ini("f6")
corte_ini = ini("f7")
intensidade = ini("f8")
tosya = em("f8", "03/12")
relatos = max(tosya, em("f8", "14") - 1)
pergunta = ini("f9")
fecho = ini("f10")
abre_fim = min(5.1, attu)
mundo = {"lon": 194, "lat": -4}
americas = {"lon": 282, "lat": 5}
norte_pacifico = {"lon": 175, "lat": 49}
oriental = {"lon": 151, "lat": 13}

# O fundo de satélite dá contexto continental. Os planos aproximados usam a base vetorial.
planos = [
    (0, norte_pacifico, 2.7, 3.0),
    (attu, ATTU, 5.3, 5.85),
    (shake_attu, ATTU, 6.05, 6.65),
    (panorama, mundo, .95, 1.04),
    (bolivia, BOLIVIA, 5.3, 5.7),
    (venezuela, VENEZUELA, 5.6, 6.0),
    (semana, mundo, .98, 1.07),
    (corte_ini, mundo, 1.07, 1.07),
    (intensidade, norte_pacifico, 2.7, 2.9),
    (tosya, TOSYA, 5.65, 6.25),
    (pergunta, americas, 1.04, 1.10),
    (fecho, oriental, 1.04, 1.09),
]
camera = []
for i, (a, centro, z0, z1) in enumerate(planos):
    b = planos[i + 1][0] if i + 1 < len(planos) else DUR
    coord = local(centro) if isinstance(centro, str) else centro
    camera.extend([k(a, coord, z0), k(max(a, b - .04), coord, z1)])

sat = {"base": "sat/mundo-integral.jpg", "bbox": [-180, -85.051129, 180, 85.051129],
       "tint": [165, 177, 200]}
vetor = [{"ini": attu, "fim": panorama}, {"ini": bolivia, "fim": semana},
         {"ini": tosya, "fim": pergunta}]
placas = [{"ini": -2, "fim": corte_ini}, {"ini": intensidade, "fim": fecho}]
ondas = [
    onda(eid, a, b, [255, 201, 89], raio)
    for eid, a, b, raio in (
        (ATTU, -2, attu, 270),
        (ATTU, attu, shake_attu, 175),
        (BOLIVIA, bolivia, venezuela, 120),
        (VENEZUELA, venezuela, semana, 120),
    )
]
shake = [
    {"id": eid, "ini": a, "fim": b, "linhas": contornos(eid), "passo": .22}
    for eid, a, b in ((ATTU, shake_attu, panorama), (TOSYA, tosya, pergunta))
]
corte = {
    "ini": corte_ini, "fim": intensidade, "titulo": "ONDE O TERREMOTO COMEÇA",
    "max_km": 650, "crosta_km": 35, "passo_km": 100,
    "predios": [],
    "marcas": [
        {"nome": nome, "mag": mag(eid), "prof": prof(eid), "x": x, "t": tempo, "cor": cor}
        for eid, nome, x, tempo, cor in (
            (FIJI, "04/12 · FIJI", 292, em("f7", "Fiji"), LAR),
            (DORSAL, "05/12 · DORSAL", 700, em("f7", "Dorsal"), AZUL),
        )
    ],
}
sismos = [
    {"id": "dia", "ini": panorama, "fim": m45, "dur": 3.0, "base": 5,
     "dados": pontos(DIA), "relogio": "USGS · ÚLTIMAS 24 H"},
    {"id": "dia45", "ini": m45, "fim": bolivia, "dur": 1.15, "base": 8,
     "dados": pontos(DIA_45), "relogio": "USGS · 24 H · M 4,5+"},
    {"id": "sem", "ini": semana, "fim": corte_ini, "dur": 2.3, "base": 5.5,
     "dados": pontos(SEM), "relogio": "USGS · ÚLTIMOS 7 DIAS"},
]
pinos = [
    pino(ATTU, "ILHAS ALEUTAS · ALASCA", abre_fim, panorama, 90),
    pino(BOLIVIA, "PERTO DE CAMARGO · BOLÍVIA", bolivia, venezuela, 82),
    pino(VENEZUELA, "PERTO DE GÜIRIA · VENEZUELA", venezuela, semana, 82),
    pino(TOSYA, "PERTO DE TOSYA · TURQUIA", tosya, pergunta, 100),
]
hero = [{
    "ini": -1, "fim": abre_fim,
    "html": f'<div class="dt">{DATA}</div>'
            '<div class="t1" style="font-size:113px">TERREMOTO<br>GRANDE</div>'
            f'<div class="t2" style="font-size:75px;margin-top:16px">MAGNITUDE {mag(ATTU)}</div>'
            '<div class="t4">Ilhas Aleutas, Alasca · 08/12</div>',
}]

nomes_sem = {FIJI: "04/12 · Fiji", DORSAL: "05/12 · Dorsal do Pacífico Leste"}
paineis = [
    itens(abre_fim, attu, "MAIOR TERREMOTO DAS ÚLTIMAS 24 H",
          [(abre_fim, f"M {mag(ATTU)} · Ilhas Aleutas")], "USGS · Coleta às 04h BRT"),
    painel(attu, shake_attu, "ILHAS ALEUTAS · 08/12", prof(ATTU), 0, LAR,
           "KM DE PROFUNDIDADE", "19h13 BRT · 270 km a sudeste de Attu Station"),
    itens(shake_attu, noaa, "SHAKEMAP · ILHAS ALEUTAS",
          [(shake_attu, "Contornos de intensidade estimada")], "USGS · Escala Mercalli modificada"),
    itens(noaa, panorama, "BOLETIM INFORMATIVO · NOAA",
          [(noaa, "Sem ameaça de tsunami para este evento")], "Emitido em 08/12 às 19h21 BRT"),
    itens(panorama, total_dia, "USGS · ÚLTIMAS 24 HORAS",
          [(panorama, "08/12 a 09/12 · Coleta às 04h BRT")]),
    painel(total_dia, m45, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA), 0, "#fff",
           "TERREMOTOS", "USGS · 08/12 a 09/12 · Coleta às 04h BRT", dur=1.0),
    painel(m45, bolivia, "MUNDO · ÚLTIMAS 24 HORAS", len(DIA_45), 0, VERM,
           "DE M 4,5 OU MAIS", "Traços laranja · Limites das placas tectônicas", dur=1.0),
    painel(bolivia, venezuela, "CAMARGO, BOLÍVIA · 08/12", prof(BOLIVIA), 0,
           LAR, "KM DE PROFUNDIDADE", "USGS · Hora de origem 08h59 BRT"),
    itens(venezuela, semana, "GÜIRIA, VENEZUELA · 09/12",
          [(venezuela, "M 4,6 · 42 km a nor-noroeste de Güiria")], "USGS · 01h04 BRT"),
    {"ini": semana, "fim": corte_ini,
     "k": f"7 DIAS · {len(SEM)} DE M 4,5+ · {len(SEM_60)} DE M 6+",
     "ranking": {"itens": [{"nome": nomes_sem[f["id"]], "v": f["properties"]["mag"]} for f in SEM_60],
                 "cor": LAR, "cor_top": VERM, "dec": 1, "ini": semana, "dur": 1.05},
     "l": "USGS · 02/12 a 09/12 · Barras em magnitude"},
    itens(intensidade, tosya, "COMO LER O MAPA",
          [(intensidade, "Magnitude · Tamanho do terremoto"),
           (em("f8", "Intensidade"), "Intensidade · Quanto o solo treme em cada lugar")],
          "USGS · Magnitude e intensidade"),
    itens(tosya, relatos, "TOSYA, TURQUIA · 03/12",
          [(tosya, "M 5,4 · A mesma magnitude das Aleutas")], "USGS ShakeMap · Intensidade estimada"),
    painel(relatos, pergunta, "TOSYA, TURQUIA · 03/12", EVENTOS[TOSYA]["properties"]["felt"], 0,
           AZUL, "RELATOS DE PERCEPÇÃO", "USGS Did You Feel It? · Contornos do ShakeMap", dur=1.0),
    itens(pergunta, fecho, "COMO ESTÁ O CLIMA NA SUA CIDADE?", []),
]
cta = {"ini": fecho, "fim": DUR + 1, "a": "APRENDA IA", "b": "inema.club"}

fontes = [
    {"ini": a, "fim": b, "html": fonte}
    for a, b, fonte in (
        (-1, shake_attu, "USGS · us6000uh2w · Ondas esquemáticas · Horário de Brasília"),
        (shake_attu, noaa, "USGS ShakeMap · us6000uh2w · Intensidade estimada"),
        (noaa, panorama, "NOAA / NTWC · Boletim informativo nº 1 · tsunami.gov"),
        (panorama, bolivia, "USGS · Catálogo de 24 h · Limites de placas PB2002"),
        (bolivia, semana, "USGS · Catálogo de 24 h · Ondas esquemáticas"),
        (semana, corte_ini, "USGS · Catálogo dos últimos 7 dias · Horário de Brasília"),
        (corte_ini, intensidade, "USGS · Corte esquemático · Profundidade em escala"),
        (intensidade, tosya, "USGS · Magnitude e intensidade"),
        (tosya, pergunta, "USGS ShakeMap e Did You Feel It? · us6000ufap"),
        (pergunta, DUR + 1, "INEMA · inema.club"),
    )
]

# ---------- legenda karaokê ----------
AM = "#FACC15"
CORES = {"terremoto": AM, "tremores": AM, "profundidade": AM, "intensidade": AM}
LUGAR = {"aleutas", "attu", "alasca", "bolivia", "camargo", "guiria", "venezuela",
         "tosya", "turquia", "fiji", "dorsal", "pacifico", "hipocentro",
         "epicentro", "inema", "inemaclub", "cidade", "brasilia", "tsunami"}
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
